
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x02757E3C ==")
off = 0x02757E3C - BASE
for i in md.disasm(img[off:off+0x60], 0x02757E3C):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.run(max_ins=30_000_000)
f = sorted(a for a in ex if 0x02757E3C <= a < 0x02758000)
print()
print("executed in range:", len(f), "last:", hex(f[-1]) if f else None)
for a in f[:30]:
    print("   %08X" % a)
