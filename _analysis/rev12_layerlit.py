
"""解析 0x024F3C20 里的 pc 相对字面量，确认 fp 指向什么。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def hx(a,n=32): return " ".join("%02X"%b for b in IMG[a-BASE:a-BASE+n])
print("=== 0x024F3CF0 的 ldr fp,[pc,#0xd9c] ===")
lit=0x024F3CF4+0xd9c
print("  字面量地址 0x%08X -> 值 0x%08X"%(lit,u32(lit)))
print("")
print("=== 函数 0x024F3C20 里所有 ldr ..[pc,#..] 字面量 ===")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for i in md.disasm(bytes(IMG[0x024F3C20-BASE:0x024F3C20-BASE+0x500]),0x024F3C20):
    s=i.op_str
    if "[pc," in s and "#" in s:
        try:
            d=int(s.split("[pc,")[1].split("]")[0].strip().lstrip("#"),16)
            va=i.address+8+(d if d<0x800 else d-0x1000)
            print("  0x%08X %-8s %-28s -> [0x%08X] = 0x%08X"%(i.address,i.mnemonic,s,va,u32(va)))
        except Exception as e:
            pass
print("")
print("=== 0x404A7900 处的 32 字节（层表内容）===")
print("  ", hx(0x404A7900))
print("=== 0x404A7980 处 32 字节 ===")
print("  ", hx(0x404A7980))
print("")
print("=== 0x024F4A90 附近 32 字节 ===")
print("  ", hx(0x024F4A90))
