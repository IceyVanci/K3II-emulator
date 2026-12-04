import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.router.track_sites=True
c.run(max_ins=1_140_000_000)
for tgt in ("blk20a8","gpio","pinmux","sric","usio"):
    w=c.router.write_sites.get(tgt,set()); r=c.router.read_sites.get(tgt,set())
    print("%s: %d write sites, %d read sites" % (tgt,len(w),len(r)))
    print("   W: %s" % (",".join("0x%08X"%p for p in sorted(w)[:12]) or "-"))
    print("   R: %s" % (",".join("0x%08X"%p for p in sorted(r)[:12]) or "-"))
