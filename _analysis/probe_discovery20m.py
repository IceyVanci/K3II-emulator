
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=20000000)
print("ins=%d pc=%s stop=%s journal=%d filled=%d" % (
    st["instructions"], st["pc"], st["stop_reason"], st["journal"], st["filled_pages"]))
print("exc:", st["exceptions"]["counts"], " console:", repr(st["console"][:120]))
pages = collections.Counter()
for r in cpu.journal.records:
    if r.region == "UNMAPPED":
        pages[r.addr >> 12] += 1
print("distinct unmapped pages:", len(pages))
rows = sorted(pages.items())
for p, n in rows[:40]:
    print("   0x%08X  x%d" % (p << 12, n))
print("...")
for p, n in rows[-10:]:
    print("   0x%08X  x%d" % (p << 12, n))
