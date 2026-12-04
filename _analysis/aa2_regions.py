import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True)
for a in (0xFFDE0000,0xFFEE0000,0xFFE70000,0xFFFF0000,0xFFF00000):
    hit=None
    for d in c.router.devices:
        if d.base<=a<d.base+d.size: hit=d; break
    print("0x%08X -> %s" % (a, (hit.name+" base=0x%08X size=0x%X"%(hit.base,hit.size)) if hit else "(未映射)"))
print("")
print("已登记设备:")
for d in sorted(c.router.devices, key=lambda x:x.base):
    print("   0x%08X size=0x%-6X %s" % (d.base,d.size,d.name))
