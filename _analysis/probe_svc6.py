
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
res = collections.Counter()
vals = collections.Counter()
def h(uc, addr, size, user):
    r0 = uc.reg_read(A.UC_ARM_REG_R0)
    res["zero" if r0 == 0 else "nonzero"] += 1
    vals[r0] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02544CC0, end=0x02544CC0)
st = cpu.run(max_ins=780000)
print("svc#6 returns:", dict(res))
print("distinct return values:", len(vals))
for v, n in vals.most_common(10):
    print("   0x%08X x%d" % (v, n))
