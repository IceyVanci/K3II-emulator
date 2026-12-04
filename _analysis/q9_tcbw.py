
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
LO, HI = 0x409F8000, 0x409F8060
log = []
def on_write(uc, access, address, size, value, user):
    if LO <= address < HI:
        log.append((cpu.ins, address, size, value & 0xFFFFFFFF if size == 4 else value,
                    uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "writes to INIT TCB:", len(log))
for l in log:
    print("   ins=%-9d [0x%08X] <- 0x%08X (size %d)  from pc=0x%08X" % (l[0], l[1], l[3], l[2], l[4]))
