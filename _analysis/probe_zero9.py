
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SPSR
img = open("_analysis/p0_image.bin","rb").read()

cpu = Cpu(img, mode="strict", with_devices=True)
seq = []
armed = [False]
def on_code(uc, addr, size, user):
    if armed[0] and len(seq) < 40:
        seq.append(addr)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

def hook(uc, intno, user):
    pc = uc.reg_read(UC_ARM_REG_PC)
    if intno == 2:
        cpsr = uc.reg_read(UC_ARM_REG_CPSR)
        uc.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | 0x13 | 0x80 | 0x100)
        uc.reg_write(UC_ARM_REG_SPSR, cpsr)
        uc.reg_write(UC_ARM_REG_LR, pc)
        uc.reg_write(UC_ARM_REG_PC, 0x022EC204)
        armed[0] = True
    else:
        uc.emu_stop()
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, hook)
st = cpu.run(entry=0x02000200, max_ins=200000)
print("ins", st["instructions"], st["stop_reason"], st["error"])
print("seq:", ["0x%08X"%a for a in seq[:30]])
