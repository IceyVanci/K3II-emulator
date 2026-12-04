
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.router.log_limit = 100000
cpu.run(max_ins=4000000)
per = collections.Counter()
vals = collections.defaultdict(set)
for pc, addr, val, size in cpu.router.log:
    if 0xF8100000 <= addr < 0xF8103000:
        off = addr - 0xF8100000
        per[off] += 1
        vals[off].add(val)
print("F810 block writes by offset:")
for off, n in sorted(per.items(), key=lambda kv: -kv[1])[:20]:
    vs = sorted(vals[off])
    print("   0x%04X  x%-4d values=%s" % (off, n, ["%08X"%v for v in vs[:6]]))
