
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_HOOK_MEM_WRITE, UC_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
LO, HI = 0x40308800, 0x40308C00
hits = []
def on_w(uc, access, address, size, value, user):
    if address < HI and address + size > LO and value:
        hits.append((c.ins, address, size, value, uc.reg_read(UC_ARM_REG_PC)))
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
c.run(max_ins=1_140_000_000)
print("non-zero writes total:", len(hits))
print("--- last 24 ---")
for x in hits[-24:]:
    print("   ins=%-12d addr=0x%08X size=%d val=0x%08X pc=0x%08X" % x)
pcs = {}
for ins, a, sz, v, pc in hits:
    pcs.setdefault(pc, 0)
    pcs[pc] += 1
print("--- writing PCs ---")
for pc, n in sorted(pcs.items(), key=lambda kv: -kv[1])[:10]:
    print("   pc=0x%08X  x%d" % (pc, n))
