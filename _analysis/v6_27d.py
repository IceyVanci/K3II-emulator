
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
first = {}
last = {}
def on_code(uc, a, s, u):
    if 0x027D0000 <= a < 0x027E0000:
        if a not in first:
            first[a] = c.ins
        last[a] = c.ins
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=30_000_000)
print("ins=%d console=%d  0x027Dxxxx distinct PCs: %d" % (s["instructions"], s["console_chars"], len(first)))
if first:
    print("  earliest hit ins =", min(first.values()), " latest =", max(last.values()))
    # 按时间分桶
    buckets = collections.Counter(v // 5_000_000 for v in first.values())
    print("  first-hit distribution by 5M bucket:", dict(sorted(buckets.items())))
