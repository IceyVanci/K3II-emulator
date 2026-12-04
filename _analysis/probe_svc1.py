
import sys
sys.path.insert(0, ".")
import unicorn
import unicorn.arm_const as A
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
mu = cpu.mu

pre = {}
def on_code(uc, addr, size, user):
    if addr in (0x022ECD28, 0x022ECD2C):
        pre[addr] = dict(pc=uc.reg_read(A.UC_ARM_REG_PC), cpsr=uc.reg_read(A.UC_ARM_REG_CPSR),
                         lr=uc.reg_read(A.UC_ARM_REG_LR), sp=uc.reg_read(A.UC_ARM_REG_SP),
                         spsr=uc.reg_read(A.UC_ARM_REG_SPSR), r0=uc.reg_read(A.UC_ARM_REG_R0))
mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=0x022ECD28, end=0x022ECD2F)

state = {}
def on_intr(uc, intno, user):
    state.update(intno=intno, pc=uc.reg_read(A.UC_ARM_REG_PC), cpsr=uc.reg_read(A.UC_ARM_REG_CPSR),
                 lr=uc.reg_read(A.UC_ARM_REG_LR), sp=uc.reg_read(A.UC_ARM_REG_SP),
                 spsr=uc.reg_read(A.UC_ARM_REG_SPSR), r0=uc.reg_read(A.UC_ARM_REG_R0),
                 r7=uc.reg_read(A.UC_ARM_REG_R7))
    uc.emu_stop()
mu.hook_add(unicorn.UC_HOOK_INTR, on_intr)

cpu.run(entry=0x02000200, max_ins=200000)
for k,v in pre.items():
    print("PRE  %08X  pc=%08X cpsr=%08X mode=%02X lr=%08X sp=%08X spsr=%08X r0=%08X" % (k,v["pc"],v["cpsr"],v["cpsr"]&0x1F,v["lr"],v["sp"],v["spsr"],v["r0"]))
print("INTR pc=%08X cpsr=%08X mode=%02X lr=%08X sp=%08X spsr=%08X r0=%08X r7=%08X" % (
    state["pc"], state["cpsr"], state["cpsr"]&0x1F, state["lr"], state["sp"], state["spsr"], state["r0"], state["r7"]))
