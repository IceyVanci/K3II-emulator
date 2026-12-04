
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
trans = []
last = [None]
def h(uc, addr, size, user):
    i = (uc.reg_read(A.UC_ARM_REG_CPSR) >> 7) & 1
    if last[0] is None:
        last[0] = i; trans.append((cpu.ins, i))
    elif i != last[0]:
        last[0] = i; trans.append((cpu.ins, i))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("I-bit transitions:", len(trans))
opens = [t for t in trans if t[1] == 0]
print("times interrupts were ENABLED:", len(opens))
for t in trans[:20]:
    print("   ins=%-9d I=%d" % t)
print("...")
for t in trans[-8:]:
    print("   ins=%-9d I=%d" % t)
