
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
off_cnt = collections.Counter()
def on_r(uc, access, address, size, value, user):
    if 0xD0001000 <= address < 0xD0003000:
        off_cnt[(address - 0xD0001000, size)] += 1
c.mu.hook_add(UC_HOOK_MEM_READ, on_r)
s = c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s console=%d" % (s["instructions"], s["stop_reason"], s["console_chars"]))
print("GPIO/pinmux reads (offset, size) count:", len(off_cnt), "total", sum(off_cnt.values()))
for (o, sz), n in off_cnt.most_common(15):
    print("   +0x%04X size=%d  x%d" % (o, sz, n))
