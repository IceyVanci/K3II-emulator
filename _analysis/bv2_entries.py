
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
def reach(start, target=0x026736E4, cap=6000):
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
                if m=="bl":
                    a+=4; continue
                a=t; continue
            if m in ("bx","blx","mov") and op.startswith("pc"): break
            a+=4
    return False
cands=[t for t in targets if 0x02672000<=t<0x026736E4]
ok=[t for t in sorted(cands) if reach(t)]
print("能到达 0x026736E4 的入口（按地址升序）：")
for t in ok: print("   0x%08X  ← 调用点 %s"%(t,", ".join("0x%08X"%x for x in targets[t][:4])))
print("")
print("最早的一个 = 0x%08X"%(ok[0] if ok else 0))
