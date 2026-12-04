
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u8(a): return uc.mem_read(a,1)[0]
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
INIT=0x409F8008; EM=0x409F80F8
print("INIT  TCB+0x3B = 0x%02X   +0x3C = 0x%02X   +0x08 = %d  +0x0C = 0x%08X" % (
    u8(INIT+0x3B), u8(INIT+0x3C), u32(INIT+8), u32(INIT+0x0C)))
print("EMTsk TCB+0x3B = 0x%02X   +0x3C = 0x%02X   +0x08 = %d  +0x0C = 0x%08X" % (
    u8(EM+0x3B), u8(EM+0x3C), u32(EM+8), u32(EM+0x0C)))
print("EMTsk TCB+0x3E/0x3F = 0x%02X 0x%02X" % (u8(EM+0x3E), u8(EM+0x3F)))
print()
print("每 CPU 块 0x409F6820：+0x34=0x%08X +0x38=0x%08X" % (u32(0x409F6820+0x34), u32(0x409F6820+0x38)))
print("TPIDRPRW = 0x%08X" % S.read_tpidrprw(c))
print("CPSR = 0x%08X  PC = 0x%08X" % (uc.reg_read(16+0), uc.reg_read(15)) if False else "")
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC
print("CPSR=0x%08X PC=0x%08X" % (uc.reg_read(UC_ARM_REG_CPSR), uc.reg_read(UC_ARM_REG_PC)))
