
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.router.log_limit = 100000
cpu.run(max_ins=4000000)
per = collections.defaultdict(list)
for pc, addr, val, size in cpu.router.log:
    if 0xF8101000 <= addr < 0xF8102000:
        per[addr - 0xF8100000].append((val, pc))
print("IC 区 (0xF8101xxx) 写：")
for off in sorted(per):
    vals = [v for v, _ in per[off]]
    bits = set()
    for v in vals:
        for b in range(32):
            if v == (1 << b): bits.add(b)
    print("   0x%04X  x%-3d values=%s  single-bits=%s" % (
        off, len(vals), ["%08X"%v for v in sorted(set(vals))[:8]], sorted(bits)))
