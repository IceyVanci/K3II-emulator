
import sys, collections, time
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u):
    if 0x02660000 <= a < 0x02680000:
        ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
t0 = time.time()
st = c.run(max_ins=1_140_000_000)
print("elapsed %.1fs ins=%d" % (time.time()-t0, st["instructions"]))
print("PCs executed in 0x02660000..0x02680000:", len(ex))
b = collections.Counter((a >> 12) << 12 for a in ex)
for k, v in b.most_common(12):
    print("   0x%08X  %d" % (k, v))
print("min=0x%08X max=0x%08X" % (min(ex), max(ex)) if ex else "none")
