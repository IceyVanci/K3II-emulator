
"""看 CMatrixSwitchService 的两个关键前置：0x0209BE68 与 0x0209C02C，以及 this+0x24 的来源。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for entry,n,label in ((0x0209BE68,26,"前置处理 0x0209BE68"),(0x0209C02C,30,"轮询入口 0x0209C02C")):
    print("=== %s ==="%label)
    k=0
    for i in md.disasm(bytes(IMG[entry-BASE:entry-BASE+n*4+16]),entry):
        lit=""
        if "[pc," in i.op_str:
            try:
                dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
                va=i.address+8+(dd if dd<0x800 else dd-0x1000)
                lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
            except Exception: pass
        print("0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); k+=1
        if k>=n: break
    print("")
print("=== 谁往 +0x24 存东西（在 0x0209B800-0x0209C800 内找 str.*#0x24]）===")
for a in range(0x0209B800, 0x0209C800, 4):
    w=u32(a)
    if (w & 0xFFFFF000)==0xE5800024 or (w & 0xFFFFF000)==0xE5800024:
        print("   0x%08X: 0x%08X"%(a,w))
