
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x022ED6E0 .. 0x022ED750 ==")
off = 0x022ED6E0 - BASE
for i in md.disasm(img[off:off+0x70], 0x022ED6E0):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.run(max_ins=30_000_000)
print()
print("执行情况（0x022ED6E0..0x022ED750）:")
for a in range(0x022ED6E0, 0x022ED750, 4):
    print("   %08X %s" % (a, "EXEC" if a in ex else "----"))
