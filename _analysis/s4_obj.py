
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
OBJ = 0x40B2F998
w = []
def on_w(uc, access, address, size, value, user):
    if OBJ - 0x40 <= address < OBJ + 0x60:
        w.append((c.ins, address - OBJ, value & 0xFFFFFFFF if size == 4 else value, size,
                  uc.reg_read(UC_ARM_REG_PC)))
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
s = c.run(max_ins=20_000_000)
print("console", s["console_chars"], "writes into object window:", len(w))
for x in w[:20]:
    print("   ins=%-9d +0x%03X <- 0x%08X (size %d) pc=0x%08X" % x)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print("object dump 0x%08X:" % OBJ)
for k in range(0, 0x40, 4):
    print("   +0x%02X = 0x%08X" % (k, rd(OBJ + k) or 0))
