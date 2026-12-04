
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
SLOT_LO, SLOT_HI = 0x022F3524, 0x022F3524 + 161*4
REC_LO, REC_HI = 0x409F2808, 0x409F7548 + 0x40
w = []
def on_write(uc, access, address, size, value, user):
    if SLOT_LO <= address < SLOT_HI:
        w.append(("SLOT", cpu.ins, address, value & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_PC)))
    elif REC_LO <= address < REC_HI:
        w.append(("REC", cpu.ins, address, value & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])
print("writes into ISR slots:", sum(1 for x in w if x[0]=="SLOT"))
for x in [y for y in w if y[0]=="SLOT"][:20]:
    print("   %s ins=%-9d [0x%08X] <- 0x%08X pc=0x%08X" % x)
print("writes into interrupt records:", sum(1 for x in w if x[0]=="REC"))
for x in [y for y in w if y[0]=="REC"][:20]:
    print("   %s ins=%-9d [0x%08X] <- 0x%08X pc=0x%08X" % x)
