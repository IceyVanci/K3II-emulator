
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
ex = set()
def on_code(uc, a, s, u): ex.add(a)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=20000000)
print("ins", st["instructions"], "ticks", st["timer_ticks"], "distinct pc", len(ex))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== 0x021295A0 .. ==")
off = 0x021295A0 - BASE
for i in md.disasm(img[off:off+0xA0], 0x021295A0):
    mark = "EXEC" if i.address in ex else "    "
    print("  %s %08X  %-8s %s" % (mark, i.address, i.mnemonic, i.op_str))
print()
print("== 0x0213D520 .. ==")
off = 0x0213D520 - BASE
for i in md.disasm(img[off:off+0x80], 0x0213D520):
    mark = "EXEC" if i.address in ex else "    "
    print("  %s %08X  %-8s %s" % (mark, i.address, i.mnemonic, i.op_str))
