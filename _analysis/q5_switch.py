
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

CB = 0x409F6820
log = []
def on_write(uc, access, address, size, value, user):
    if CB <= address < CB + 0x20:
        log.append((cpu.ins, address - CB, value & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)

st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "writes to per-cpu block:", len(log))
from collections import Counter
print("by offset:", Counter(l[1] for l in log).most_common())
print()
print("first 12:")
for l in log[:12]:
    print("   ins=%-9d +0x%02X <- 0x%08X   from pc=0x%08X" % l)
print("last 20:")
for l in log[-20:]:
    print("   ins=%-9d +0x%02X <- 0x%08X   from pc=0x%08X" % l)
