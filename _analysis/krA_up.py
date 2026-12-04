
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=48):
    o=a-BASE
    if not (0<=o<N): return ""
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n])
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
# build caller map once
calls={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F000000)==0x0B000000 and (w & 0xF0000000)!=0xF0000000:
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        calls.setdefault(t,[]).append(BASE+o)
def litstrs(lo,hi):
    out=[]
    for o in range(lo-BASE,hi-BASE,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        a=BASE+o
        if (w & 0x0F7F0000)==0x051F0000 or (w & 0x0F7F0000)==0x059F0000:
            imm=(w & 0xFFF) if (w & 0x00800000) else -(w & 0xFFF)
            t=a+8+imm
            v=u32(t)
            if v and 0x02000000<=v<0x03000000:
                s=txt(v,40)
                if sum(1 for c in s[:24] if 32<=ord(c)<127)>=12: out.append((a,t,s))
    return out
def dis(lo,hi,label):
    print("=== %s 0x%08X..0x%08X ==="%(label,lo,hi))
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        print("  0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
    print("")
def fnstart_ctx(a, n=0x400):
    for k in range(a-BASE, max(0,a-BASE-n), -4):
        w=struct.unpack_from("<I",IMG,k)[0]
        if (w & 0xFFFF4000)==0xE92D4000: return BASE+k
    return None
print("=== 含 0x02524D00 的函数 ===")
# find call site of 0x2518B10 near 0x02524D00
l=[a for a in calls.get(0x02518B10,[]) if a<0x02525000]
print("  0x02518B10 的调用点: %s"%["0x%08X"%x for x in l])
for cs in l:
    lo=fnstart_ctx(cs) or (cs-0x100)
    hi=cs+0x80
    dis(lo,hi,"调用 set_bits 的函数")
    print("  该函数引用的字符串:")
    for a,t,s in litstrs(lo,hi):
        print("    0x%08X -> 0x%08X '%s'"%(a,t,s))
print("")
print("=== 递归上溯 3 层 ===")
cur=[fnstart_ctx(cs) for cs in l if fnstart_ctx(cs)]
seen=set()
for lvl in range(3):
    nxt=[]
    for f in cur:
        if f in seen: continue
        seen.add(f)
        us=calls.get(f,[])
        print("  L%d 0x%08X 被 %d 处调用: %s"%(lvl+1,f,len(us),", ".join("0x%08X"%x for x in us[:6])))
        for u in us[:4]:
            fs=fnstart_ctx(u)
            print("       0x%08X (函数入口~0x%08X)"%(u, fs or 0))
        nxt.extend([fnstart_ctx(u) for u in us[:6] if fnstart_ctx(u)])
    cur=nxt
print("")
dis(0x256b470,0x256b530,"设备对象基类 0x256b4xx")
