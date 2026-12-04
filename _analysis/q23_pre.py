
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
dev = None
for d in cpu.router.devices:
    if d.base == 0x20040000:
        dev = d; break
dev.set_word(0x24, 1)
print("pre-set 0x20040024 = 1")
cnt = collections.Counter()
def on_code(uc, a, s, u):
    if cpu.ins > 5_000_000: cnt[a] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=8000000)
print("stop=%s ins=%d ticks=%d taken=%d wfi=%d console=%d" % (
    st["stop_reason"], st["instructions"], st["timer_ticks"], st["irq"]["taken"],
    st["wfi"], st["console_chars"]))
print("console:", repr(st["console"][:300]))
print("top PCs after 5M:")
for a, n in cnt.most_common(8):
    print("   0x%08X %d" % (a, n))
