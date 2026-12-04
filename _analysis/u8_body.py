
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
st = {"on": False, "seq": []}
def on_code(uc, a, s, u):
    if a == 0x027DB368 and c.ins > 40_000_000 and not st["on"]:
        st["on"] = True
    if st["on"]:
        st["seq"].append(a)
        if len(st["seq"]) > 400:
            st["on"] = False
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=45_000_000)
seq = st["seq"][:260]
print("captured", len(seq))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
prev = None
for a in seq:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  %08X  %s" % (a, txt))
