
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
trans=[]; last=[None]
def h(uc, addr, size, user):
    f = (uc.reg_read(A.UC_ARM_REG_CPSR) >> 6) & 1
    if last[0] is None:
        last[0]=f; trans.append((cpu.ins, addr, f))
    elif f != last[0]:
        last[0]=f; trans.append((cpu.ins, addr, f))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=720000)
print("ins", st["instructions"], "F transitions:", len(trans))
for t in trans[:20]:
    print("   ins=%-8d pc=%08X F=%d" % t)
