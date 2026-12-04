
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
LO, HI = 0x403081B0, 0x40308240
w = collections.Counter()
first = {}
def on_write(uc, access, address, size, value, user):
    if LO <= address < HI:
        w[address - LO] += 1
        if address - LO not in first:
            first[address - LO] = (cpu.ins, value & 0xFFFFFFFF)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)
st = cpu.run(max_ins=20000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "ticks", st["timer_ticks"])
print("write counts by offset (only nonzero):")
for off in sorted(w):
    print("   +0x%03X : %-6d first ins=%-9d val=0x%08X" % (off, w[off], first[off][0], first[off][1]))
print()
print("dump 0x403081B0 .. 0x40308230:")
for k in range(0, 0x80, 16):
    a = 0x403081B0 + k
    try:
        b = bytes(cpu.mu.mem_read(a, 16))
    except Exception:
        print("   unmapped"); break
    print("   %08X: %s  |%s|" % (a, " ".join("%02x" % x for x in b),
          "".join(chr(x) if 32 <= x < 127 else "." for x in b)))
