
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

# 基线（定时器关）覆盖
c0 = Cpu(img, mode="strict", with_devices=True)
base = set()
def h0(uc, a, s, u): base.add(a)
c0.mu.hook_add(unicorn.UC_HOOK_CODE, h0)
c0.run(max_ins=4_000_000)

# tick 开、跑到 30M
c1 = Cpu(img, mode="strict", with_devices=True)
c1.timer_enable = True
new = set()
def h1(uc, a, s, u):
    if a not in base: new.add(a)
c1.mu.hook_add(unicorn.UC_HOOK_CODE, h1)
c1.run(max_ins=30_000_000)

print("baseline PCs:", len(base), " new PCs:", len(new))
regs = collections.Counter((a >> 16) << 16 for a in new)
print("new code regions (64K), top 15:")
for k, v in regs.most_common(15):
    print("   0x%08X..   %d" % (k, v))
