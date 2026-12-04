
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True)
mu=c.mu
orig=mu.reg_read(UC_ARM_REG_CPSR)

def setmode(m):
    mu.reg_write(UC_ARM_REG_CPSR, (orig & ~0x1F) | m)

setmode(0x13); mu.reg_write(UC_ARM_REG_SP, 0xAAAA0000); mu.reg_write(UC_ARM_REG_LR, 0xAAAA0004)
setmode(0x12); mu.reg_write(UC_ARM_REG_SP, 0xBBBB0000); mu.reg_write(UC_ARM_REG_LR, 0xBBBB0004)
setmode(0x11); mu.reg_write(UC_ARM_REG_SP, 0xCCCC0000); mu.reg_write(UC_ARM_REG_R8, 0xDDDD0008)
setmode(0x13)
print("SVC SP=%08X LR=%08X" % (mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_LR)))
setmode(0x12)
print("IRQ SP=%08X LR=%08X" % (mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_LR)))
setmode(0x11)
print("FIQ SP=%08X R8=%08X" % (mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_R8)))
setmode(0x13)
print("back SVC SP=%08X LR=%08X R8=%08X" % (mu.reg_read(UC_ARM_REG_SP), mu.reg_read(UC_ARM_REG_LR), mu.reg_read(UC_ARM_REG_R8)))
print("banked regs WORKED" if mu.reg_read(UC_ARM_REG_SP)==0xAAAA0000 else "banked regs NOT distinct")
