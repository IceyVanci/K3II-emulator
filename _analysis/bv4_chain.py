
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; END=BASE+len(IMG); N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
targets={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w>>28)==0xF: continue
    k=(w>>25)&7
    if k in (0b100,0b101):
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        targets.setdefault(t,[]).append(BASE+o)
def reach(start, target, cap=8000):
    seen=set(); work=[start]; n=0
    while work and n<cap:
        a=work.pop()
        while a not in seen and BASE<=a<END and n<cap:
            seen.add(a); n+=1
            if a==target: return True
            ins=list(md.disasm(bytes(IMG[a-BASE:a-BASE+4]),a))
            if not ins: break
            i=ins[0]; m=i.mnemonic; op=i.op_str
            if m.startswith("pop") and "pc" in op: break
            if m=="bx" and op=="lr": break
            if m in ("b","bl") and op.startswith("#0x"):
                t=int(op[3:],16)
                if m=="bl": a+=4; continue
                a=t; continue
            if m in ("bx","blx","mov") and op.startswith("pc"): break
            a+=4
    return False
def fn_start(addr, back=0x3000):
    cands=[]
    for a in range(max(BASE,addr-back), addr, 4):
        w=struct.unpack_from("<I",IMG,a-BASE)[0]
        ispro = ((w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000)) or ((w & 0xFFFFF000)==0xE24DD000)
        if ispro and reach(a,addr): cands.append(a)
    return cands[-1] if cands else None
cur=0x026743B4
for step in range(6):
    fs=fn_start(cur)
    if fs is None:
        print("第 %d 层: 0x%08X 找不到函数起点"%(step,cur)); break
    cs=targets.get(fs,[])
    print("第 %d 层: 函数起点 0x%08X，调用者 %s"%(step,fs,", ".join("0x%08X"%x for x in cs[:6]) or "（无静态调用者）"))
    if not cs: break
    cur=cs[0]
