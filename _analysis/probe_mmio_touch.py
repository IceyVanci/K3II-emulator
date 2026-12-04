
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.router.log_limit = 100000
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s device_writes=%d" % (st["instructions"], st["stop_reason"], st["device_writes"]))
per = collections.Counter()
for pc, addr, val, size in cpu.router.log:
    per[addr & ~0xFFF] += 1
print("MMIO 4KiB pages touched (writes):")
for page, n in sorted(per.items()):
    print("   0x%08X  %d" % (page, n))
print()
print("read hotspots:", st["hot_reads"][:10])
