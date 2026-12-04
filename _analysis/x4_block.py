
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x025D5CBC ==")
off = 0x025D5CBC - BASE
for i in md.disasm(img[off:off+0x80], 0x025D5CBC):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.run(max_ins=30_000_000)
print()
print("该函数体内执行过的 PC（前 40 个）:")
f = sorted(a for a in ex if 0x025D5CBC <= a < 0x025D5E00)
print("   count =", len(f))
for a in f[:40]:
    print("   %08X" % a)
