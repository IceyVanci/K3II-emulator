
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
seen = collections.Counter()
def on_code(uc, a, s, u):
    if 45_000_000 <= c.ins <= 46_000_000:
        seen[a] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=46_000_000)
print("ins=%d console=%d distinct in 45..46M = %d" % (s["instructions"], s["console_chars"], len(seen)))
tot = sum(seen.values())
print("total executions in that window:", tot)
for a, n in seen.most_common(20):
    print("   0x%08X  %d" % (a, n))
