
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
LO, HI = 0x403081E0, 0x403081F0
ws = []
def on_write(uc, access, address, size, value, user):
    if LO <= address < HI:
        ws.append((cpu.ins, address, value & 0xFFFFFFFF if size == 4 else value, size,
                   uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)
st = cpu.run(max_ins=20000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "ticks", st["timer_ticks"])
print("writes into 0x403081E0..0x403081F0:", len(ws))
for w in ws[:15]:
    print("   ins=%-9d [0x%08X] <- 0x%08X (size %d) pc=0x%08X" % w)
def rd(a): return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
print("final: [E0]=0x%08X [E4]=0x%08X [E8]=0x%08X" % (rd(0x403081E0), rd(0x403081E4), rd(0x403081E8)))
print("       [EC]=0x%08X [F0]=0x%08X [F4]=0x%08X" % (rd(0x403081EC), rd(0x403081F0), rd(0x403081F4)))
