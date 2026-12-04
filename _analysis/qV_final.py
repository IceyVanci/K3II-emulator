
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
hits = []
def on_code(uc, address, size, user):
    if address == 0x025CD64C:
        hits.append((cpu.ins, uc.reg_read(UC_ARM_REG_R0)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("irq taken", st["irq"]["taken"], "default-thunk hits", len(hits))
for h in hits[:8]:
    print("   ins=%-9d r0=0x%08X" % h)

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
lit = int.from_bytes(img[0x025CD64C+8-BASE:0x025CD64C+12-BASE], "little")
print("literal used by the thunk: 0x%08X" % lit)
print("  [lit]      = 0x%08X" % (rd(lit) or 0))
p1 = rd(lit) or 0
print("  [[lit]+0x28] = 0x%08X" % (rd(p1+0x28) or 0))
p2 = rd(p1+0x28) or 0
print("  [...+0xAC]   = 0x%08X" % (rd(p2+0xAC) or 0))
