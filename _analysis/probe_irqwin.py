
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
trans = []
last = [None]
open_ins = [0]
def hook(uc, addr, size, user):
    i = (uc.reg_read(A.UC_ARM_REG_CPSR) >> 7) & 1
    if last[0] is None:
        last[0] = i; trans.append((cpu.ins, i))
    elif i != last[0]:
        last[0] = i; trans.append((cpu.ins, i))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook)
st = cpu.run(max_ins=1500000)
print("ins", st["instructions"], "stop", st["stop_reason"])
print("I-bit transitions:", len(trans))
for t in trans[:40]:
    print("   ins=%-9d I=%d" % t)
print("...")
for t in trans[-10:]:
    print("   ins=%-9d I=%d" % t)
enabled = sum(1 for a, b in zip(trans, trans[1:]) if b[1] == 0 for _ in [0])
print("windows with I=0:", enabled)
