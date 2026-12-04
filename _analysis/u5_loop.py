
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
seq = []
def on_code(uc, a, s, u):
    if 45_000_000 <= c.ins <= 45_020_000 and len(seq) < 400:
        seq.append(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=45_020_000)
print("captured", len(seq))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
out = 0
for a in seq:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  %08X  %s" % (a, txt))
    out += 1
    if out >= 120: break
