
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
A = 0xD0002020
cnt = collections.Counter()
mine = collections.Counter()
samples = []
def on_r(uc, access, address, size, value, user):
    if 0xD0002000 <= address < 0xD0003000:
        cnt[(address, size)] += 1
        if address == A:
            mine[(address, size)] += 1
            if len(samples) < 5:
                try: v = int.from_bytes(uc.mem_read(address, size), "little")
                except Exception: v = -1
                samples.append((c.ins, address, size, v))
c.mu.hook_add(UC_MEM_READ, on_r)
s = c.run(max_ins=1_200_000_000)
print("ins=%d" % s["instructions"])
print("range top:", [("%08X" % a, sz, n) for (a, sz), n in cnt.most_common(5)])
print("equality match count:", dict(mine))
print("samples:", samples)
