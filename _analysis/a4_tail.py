
import sys, time, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
LO, HI = 1_123_940_696, 1_124_689_303
ex = collections.Counter()
def on_code(uc, a, s, u):
    if LO <= c.ins <= HI:
        ex[a] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
t0 = time.time()
st = c.run(max_ins=HI + 64)
print("elapsed %.1fs ins=%d  distinct PCs in INIT's tail = %d, executions=%d" % (
    time.time()-t0, st["instructions"], len(ex), sum(ex.values())))
regs = collections.Counter((a >> 16) << 16 for a in ex)
print("regions in the tail:")
for k, v in regs.most_common(10):
    print("   0x%08X..  %d distinct" % (k, v))
print("hottest PCs:")
for a, n in ex.most_common(10):
    print("   0x%08X  x%d" % (a, n))
