
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
cnt = collections.Counter()
def on_code(uc, a, s, u):
    if cpu.ins > 5_000_000:
        cnt[a] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=8000000)
print("irq29 8M: stop=%s ins=%d ticks=%d taken=%d wfi=%d console=%d" % (
    st["stop_reason"], st["instructions"], st["timer_ticks"], st["irq"]["taken"],
    st["wfi"], st["console_chars"]))
print("console:", repr(st["console"][:200]))
print()
print("hottest PCs after 5M:")
for a, n in cnt.most_common(12):
    print("   0x%08X  %d" % (a, n))
print()
# 这些热点落在哪个区间
regions = collections.Counter()
for a, n in cnt.items():
    regions[(a >> 16) << 16] += n
print("hot 64K regions after 5M:")
for r, n in regions.most_common(8):
    print("   0x%08X..   %d" % (r, n))
