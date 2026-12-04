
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
cpu.timer_irq = 29
state = {"left": 0, "buf": []}
orig = cpu.exc.enter_irq
def wrap(number, pc=None):
    ok = orig(number, pc)
    if ok and not state["buf"]:
        state["left"] = 60
    return ok
cpu.exc.enter_irq = wrap
def on_code(uc, address, size, user):
    if state["left"] > 0:
        state["buf"].append((cpu.ins, address))
        state["left"] -= 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=3000000)
print("irq29 taken", st["irq"]["taken"], "console", repr(st["console"][:60]))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for ins, a in state["buf"]:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception: pass
    print("  ins=%d %08X  %s" % (ins, a, txt))
