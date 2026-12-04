
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def w(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")
print("literal pools of the four thunks:")
for lit in (0x02308260, 0x02308268, 0x02308280, 0x02308288, 0x02308270, 0x02308290):
    print("   [%08X] = %08X" % (lit, w(lit)))

# 统计所有 svc 前一刻的 (r1) —— 也就是每个 thunk 传进去的函数码
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img2 = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img2, mode="strict", with_devices=True)
GATE = 0x02544CB8
hits = []
def on_code(uc, address, size, user):
    if address == GATE:
        hits.append((cpu.ins,
                     uc.reg_read(UC_ARM_REG_R1),
                     uc.reg_read(UC_ARM_REG_R0),
                     uc.reg_read(UC_ARM_REG_R2),
                     uc.reg_read(UC_ARM_REG_R7)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print()
print("svc gate hits:", len(hits))
from collections import Counter
c = Counter(h[1] for h in hits)
print("r1 (function code) histogram:")
for k, v in c.most_common(12):
    print("   0x%08X : %d" % (k, v))
c7 = Counter(h[4] for h in hits)
print("r7 histogram:", [(hex(k), v) for k, v in c7.most_common(6)])
c2 = Counter(h[3] for h in hits)
print("r2 top:", [(hex(k), v) for k, v in c2.most_common(6)])
