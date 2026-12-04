
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")

print("literal [0x21398D4] = 0x%08X" % W(0x21398D4))
print("literal [0x21398EC] = 0x%08X" % W(0x21398EC))
print("literal [0x21398E8] = 0x%08X" % W(0x21398E8))

G = W(0x21398D4)
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True

writes = []
def on_write(uc, access, address, size, value, user):
    if G - 8 <= address < G + 16:
        writes.append((cpu.ins, address, value & 0xFFFFFFFF, uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write)

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None

marks = []
def on_code(uc, address, size, user):
    if cpu.ins in (4000000, 6000000, 10000000, 20000000):
        marks.append((cpu.ins, rd(G), rd(G+4)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

st = cpu.run(max_ins=20000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "ticks", st["timer_ticks"])
print("global G=0x%08X value at end: %s / %s" % (G, rd(G), rd(G+4)))
print("samples:", marks)
print("writes to G window:", len(writes))
for w in writes[:20]:
    print("   ins=%-9d [0x%08X] <- 0x%08X from pc=0x%08X" % w)
