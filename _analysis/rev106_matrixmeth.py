
"""CMatrixSwitchService 的方法区（0x0209BDxx-0x0209C2xx）反汇编，找硬件读取点。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)

METHODS=[0x0209BFE8,0x0209BFDC,0x0209BFE4,0x0209C0B4,0x0209C0FC,0x0209BFA4,0x0209BFBC]
for m in METHODS:
    n=0
    bls=[]
    lits=[]
    print("=== 方法 0x%08X ==="%m)
    for i in md.disasm(bytes(IMG[m-BASE:m-BASE+0xA0]),m):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                v=u32(va)
                lit="   ; [0x%08X]=0x%08X"%(va,v); lits.append((va,v))
            except Exception: pass
        if i.mnemonic in ("bl","blx"):
            bls.append((i.address,i.op_str))
        print("0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
        if n>=20: break
    print("")
