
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
state = {"armed": False, "left": 0, "seq": []}
orig = c.exc.enter_irq
def wrap(number, pc=None):
    ok = orig(number, pc)
    if ok and c.ins > 40_000_000 and not state["armed"]:
        state["armed"] = True
        state["left"] = 400
    return ok
c.exc.enter_irq = wrap
def on_code(uc, a, s, u):
    if state["left"] > 0:
        state["seq"].append(a)
        state["left"] -= 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=45_000_000)
print("captured", len(state["seq"]), "ins now", c.ins)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a in state["seq"][:200]:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  %08X  %s" % (a, txt))
