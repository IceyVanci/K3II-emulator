
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
reads = collections.Counter()
def on_r(uc, access, address, size, value, user):
    if 45_000_000 <= c.ins <= 46_000_000:
        dev = c.router.find(address)
        reads[(dev.name if dev else ("img" if 0x02000000 <= address < 0x03010000 else "other"), address)] += 1
c.mu.hook_add(UC_HOOK_MEM_READ, on_r)
s = c.run(max_ins=46_000_000)
print("distinct read sites in 45..46M:", len(reads))
for (name, addr), n in reads.most_common(12):
    print("   %-10s 0x%08X  x%d" % (name, addr, n))
