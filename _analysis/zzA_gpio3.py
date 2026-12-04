
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
cnt = collections.Counter()
def on_r(uc, access, address, size, value, user):
    if 0xD0000000 <= address < 0xD0003000:
        cnt[(address, size)] += 1
c.mu.hook_add(UC_HOOK_MEM_READ, on_r)
s = c.run(max_ins=1_200_000_000)
print("ins=%d" % s["instructions"])
print("top exact addresses:")
for (a, sz), n in cnt.most_common(10):
    print("   0x%08X size=%d  x%d" % (a, sz, n))
print("total reads in 0xD0000000..0xD0003000:", sum(cnt.values()))
