
"""看看唤醒后为什么没切过去：per-cpu 结构与 idle 循环。"""
import sys
sys.path.insert(0,".")
import unicorn
from capstone import *
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
T={0x02714E1C:"slot66 main"}
def p(uc,address,size,user):
    if address in T: T[address]+=0
print("=== per-cpu 0x409F6800..0x409F6890 ===")
for off in range(0,0x90,4):
    v=rd(0x409F6800+off)
    print("   +0x%02X = 0x%08X"%(off,v or 0))
print("")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== idle 循环 0x02151A00..0x02151A60 ===")
for i in md.disasm(bytes(IMG[0x02151A00-BASE:0x02151A60-BASE]),0x02151A00):
    print("   0x%08X  %-9s %s"%(i.address,i.mnemonic,i.op_str))
print("")
print("=== 槽66 保存的上下文（TCB 0xC8/0xCC 一带）===")
TCB=0x409FBDE8
for off in (0xC0,0xC4,0xC8,0xCC,0x50,0x54,0x58,0x5C):
    print("   TCB+0x%02X = 0x%08X"%(off,rd(TCB+off) or 0))
p=rd(TCB+0xC8)
if p:
    print("   *0x%08X = 0x%08X"%(p, rd(p) or 0))
