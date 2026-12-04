
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
# BL/BLX(imm) + B target scan: build map target -> list of call sites
calls={}
branches={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F000000)==0x0B000000 and (w & 0xF0000000)!=0xF0000000:
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        calls.setdefault(t,[]).append(BASE+o)
    elif (w & 0x0F000000)==0x0A000000 and (w & 0xF0000000)!=0xF0000000:
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        branches.setdefault(t,[]).append(BASE+o)
    elif (w & 0xFE000000)==0xEA000000:
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        branches.setdefault(t,[]).append(BASE+o)
def ctx(a,nb=3):
    st=max(BASE,a-nb*4)
    out=[]
    for i in md.disasm(bytes(IMG[st-BASE:a+8-BASE]),st):
        mark=" <== " if i.address==a else "     "
        out.append("%s0x%08X %-8s %s"%(mark,i.address,i.mnemonic,i.op_str))
    return out
def report(t,name,level=1):
    cb=calls.get(t,[]); bb=branches.get(t,[])
    print("%s0x%08X  %s   callers=%d branch-in=%d" % ("  "*level,t,name,len(cb),len(bb)))
    for a in (cb+bb)[:14]:
        for line in ctx(a):
            print("  "*(level+1)+line)
        print("")
    return cb+bb
tgts=[(0x025186FC,"getc(DPU 收一字节)"),(0x02518734,"xfer(byte) 送+收"),(0x025188D0,"read reg[idx]"),
      (0x02518934,"clearbits reg"),(0x02518B10,"setbits reg?"),(0x025189A8,"probe"),(0x025184F8,"ctor"),
      (0x02518778,"bit-writer(0/1/2)"),(0x02518864,"chan reset"),(0x02518698,"chan close")]
allup=set()
for t,name in tgts:
    ups=report(t,name)
    allup.update(ups)
print("="*70)
print("=== 第二层：这些调用者所在函数的入口 ===")
# caller -> containing function: naive: nearest preceding push {..,lr} boundary
def fnstart(a):
    o=a-BASE
    for k in range(o, max(0,o-0x400), -4):
        w=struct.unpack_from("<I",IMG,k)[0]
        # push {..,lr}  = stmdb sp!,{...,lr}  0xE92D4xxx with bit14 set
        if (w & 0xFFFF4000)==0xE92D4000: return BASE+k
    return None
seen=set()
for a in sorted(allup):
    fs=fnstart(a)
    if fs and fs not in seen:
        seen.add(fs)
        ups=report(fs,"caller-function of 0x%08X"%a,1)
