
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
A = 0xD0002020
times = []
vals = collections.Counter()
def on_r(uc, access, address, size, value, user):
    if address == A:
        try: v = int.from_bytes(uc.mem_read(address, size), "little")
        except Exception: v = -1
        vals[v] += 1
        if len(times) < 10 or c.ins > 1_100_000_000:
            if len(times) < 40:
                times.append((c.ins, v))
c.mu.hook_add(UC_MEM_READ, on_r)
s = c.run(max_ins=1_200_000_000)
print("ins=%d  0xD0002020 reads=%d  distinct values=%d" % (
    s["instructions"], sum(vals.values()), len(vals)))
print("values:", vals.most_common(6))
print("first 12 (ins, value):", times[:12])
print("last  12 (ins, value):", times[-12:])
