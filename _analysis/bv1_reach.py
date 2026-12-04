
"""递归下降：判断某函数入口是否能到达 0x026736E4（避开线性反汇编在数据池上失步的问题）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; END=BASE+len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def reach(start, target=0x026736E4, cap=20000):
    seen=set(); work=[start]; n=0
    while work and n<cap:
        a=work.pop()
        while a not in seen and BASE<=a<END and n<cap:
            seen.add(a); n+=1
            if a==target: return True,n
            code=bytes(IMG[a-BASE:a-BASE+4])
            ins=list(md.disasm(code,a))
            if not ins: break
            i=ins[0]; m=i.mnemonic; op=i.op_str
            if m.startswith("pop") and "pc" in op: break
            if m=="bx" and op=="lr": break
            if m in ("b","bl"):
                if op.startswith("#0x"):
                    t=int(op[3:],16)
                    if m=="bl":
                        a+=4; continue
                    a=t; continue
                break
            if m in ("bx","blx","mov") and op.startswith("pc"): break
            a+=4
    return (target in seen), n
for cand in (0x0267362C,0x02673640,0x02673670,0x02673684,0x026736A4,0x026736B4,0x026735A4,0x02673390,0x0267334C):
    ok,n=reach(cand)
    print("   入口 0x%08X 能否到达 0x026736E4: %s (访问 %d 条)"%(cand,"是" if ok else "否",n))
