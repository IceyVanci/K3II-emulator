
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
cnt = collections.Counter()
def on_code(uc, a, s, u):
    if c.ins > 15_000_000:
        cnt[a] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=20000000)
print("ins=%d stop=%s console=%d" % (s["instructions"], s["stop_reason"], s["console_chars"]))
print("top single PCs in 15M..20M:")
for a, n in cnt.most_common(10):
    print("   0x%08X  %d" % (a, n))
tot = sum(cnt.values())
print("total counted:", tot)
top5 = sum(n for _, n in cnt.most_common(5))
print("top-5 share: %.1f%%" % (100.0 * top5 / max(1, tot)))
