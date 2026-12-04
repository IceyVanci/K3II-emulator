
import sys, collections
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
    if address == 0x025CD660:
        hits.append((cpu.ins, uc.reg_read(UC_ARM_REG_R1), uc.reg_read(UC_ARM_REG_R0)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("irq taken", st["irq"]["taken"], "vtable dispatch hits", len(hits))
print("targets:", collections.Counter(h[1] for h in hits).most_common(6))
for h in hits[:5]:
    print("   ins=%-9d handler=0x%08X r0=0x%08X" % h)

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
if hits:
    t = hits[0][1]
    print("== handler 0x%08X ==" % t)
    off = t - BASE
    for i in md.disasm(img[off:off+0x60], t):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
