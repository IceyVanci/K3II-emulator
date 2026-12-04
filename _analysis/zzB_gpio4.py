
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
A = 0xD0002020
first = [None]; last = [None]
vals = collections.Counter()
def on_r(uc, access, address, size, value, user):
    if address == A and size == 4:
        if first[0] is None: first[0] = c.ins
        last[0] = c.ins
        try:
            v = int.from_bytes(uc.mem_read(address, 4), "little")
        except Exception:
            v = -1
        vals[v] += 1
c.mu.hook_add(UC_MEM_READ, on_r)
s = c.run(max_ins=1_200_000_000)
print("ins=%d  reads=%d  first_ins=%s last_ins=%s" % (
    s["instructions"], sum(vals.values()), first[0], last[0]))
print("values:", vals.most_common(8))
