
"""验证 C-Core 的存在：0x02000420 的等待循环、0xC0001FFC 的握手、C-Core 入��。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn, collections
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
def u32(a): return int.from_bytes(IMG[a-0x02000000:a-0x02000000+4],"little")

print("=== 1) 0x02000420 附近（ep_notes 说非 A9 在这里等 0xC0001FFC==0xA55A5AA5）===")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
n=0
for i in md.disasm(bytes(IMG[0x02000410-0x02000000:0x02000410-0x02000000+0x60]),0x02000410):
    lit=""
    if "[pc," in i.op_str:
        try:
            dd=int(i.op_str.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(dd if dd<0x800 else dd-0x1000)
            lit="   ; [0x%08X]=0x%08X"%(va,u32(va))
        except Exception: pass
    print("0x%08X  %-8s %s%s"%(i.address,i.mnemonic,i.op_str,lit)); n+=1
    if n>=14: break

print("")
print("=== 2) 谁写 0xA55A5AA5、谁写 0xC0001FFC（静态搜字面量）===")
import struct
for v,label in ((0xA55A5AA5,"0xA55A5AA5"),(0xC0001FFC,"0xC0001FFC"),(0xC0001FF8,"0xC0001FF8")):
    pat=struct.pack("<I",v); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(0x02000000+j); k=j+1
    print("  %-12s 出现 %d 次: %s"%(label,len(out),[("0x%08X"%x) for x in out[:8]]))
