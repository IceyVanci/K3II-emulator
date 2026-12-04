
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True

state = {"left": 0, "buf": []}
orig = cpu.exc.enter_irq
def wrap(number, pc=None):
    ok = orig(number, pc)
    if ok:
        state["left"] = 45
        state["buf"].append(["IRQ %d" % number])
    return ok
cpu.exc.enter_irq = wrap

def on_code(uc, address, size, user):
    if state["left"] > 0:
        state["buf"].append((cpu.ins, address, uc.reg_read(UC_ARM_REG_LR)))
        state["left"] -= 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("irq taken", st["irq"]["taken"])
for e in state["buf"][:60]:
    if isinstance(e, list):
        print("=== " + e[0])
    else:
        print("   ins=%-9d pc=0x%08X lr=0x%08X" % e)
