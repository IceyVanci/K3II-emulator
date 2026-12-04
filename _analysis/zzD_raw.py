
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
raw = []
tot = [0]
def on_r(uc, access, address, size, value, user):
    if 0xD0000000 <= address < 0xD0003000:
        tot[0] += 1
        if len(raw) < 20:
            raw.append((c.ins, address, size))
c.mu.hook_add(UC_MEM_READ, on_r)
s = c.run(max_ins=1_200_000_000)
print("ins=%d total=%d" % (s["instructions"], tot[0]))
for x in raw:
    print("   ins=%-12d addr=0x%08X size=%d" % x)
