
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

c = Cpu(img, mode="strict", with_devices=True)
s = c.run(max_ins=4000000)
print("BASELINE ins=%d stop=%s console=%d writes=%d journal=%d" % (
    s["instructions"], s["stop_reason"], s["console_chars"], s["device_writes"], s["journal"]))
print("  console:", repr(s["console"][:80]))

c2 = Cpu(img, mode="strict", with_devices=True)
c2.timer_enable = True
cnt = collections.Counter()
def on_code(uc, a, sz, u):
    if c2.ins > 15_000_000: cnt[a] += 1
c2.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s2 = c2.run(max_ins=20000000)
print("TIMER ins=%d stop=%s ticks=%d taken=%d console=%d journal=%d" % (
    s2["instructions"], s2["stop_reason"], s2["timer_ticks"], s2["irq"]["taken"],
    s2["console_chars"], s2["journal"]))
print("  console:", repr(s2["console"][:300]))
print("  top PCs 15..20M:", [(hex(a), n) for a, n in cnt.most_common(4)])
