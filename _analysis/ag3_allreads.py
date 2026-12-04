import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.router.track_sites=True
c.run(max_ins=1_140_000_000)
print("device  R-sites  W-sites   read PCs")
for d in sorted(c.router.devices, key=lambda x:x.name):
    r=c.router.read_sites.get(d.name,set()); w=c.router.write_sites.get(d.name,set())
    if not r and not w: continue
    rp=",".join("0x%08X"%p for p in sorted(r)[:6])
    print("%-12s %-8d %-8d %s" % (d.name,len(r),len(w),rp))
