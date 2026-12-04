
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def W(a):
    return int.from_bytes(img[a-BASE:a-BASE+4], "little")
print("literal used at 0x025D5CD8:", hex(W(0x025D5CD8 + 8 + 0xCA8)))
print()
print("== 0x026F0AD4 ==")
off = 0x026F0AD4 - BASE
for i in md.disasm(img[off:off+0x60], 0x026F0AD4):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.run(max_ins=30_000_000)
f = sorted(a for a in ex if 0x026F0AD4 <= a < 0x026F0C38)
print()
print("该函数体内执行过的 PC 数:", len(f))
for a in f[:30]:
    print("   %08X" % a)
