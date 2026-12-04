import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from PIL import Image
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=1_140_000_000)
dev=[d for d in c.router.devices if d.name=="blk20a8"][0]
mem=bytes(dev.mem)
W,H=512,368
n=W*H*4
buf=mem[:n]
print("framebuffer bytes: %d (need %d)" % (len(buf),n))
for name,fmt in (("xrgb8888","XRGB"),("bgrx","BGRX")):
    im=Image.frombytes("RGB",(W,H),buf,fmt if fmt=="XRGB" else "BGRX")
    p="_analysis/fb_%s.png" % name
    im.save(p)
    print("saved",p)
    ex=im.getcolors(65536)
    print("   distinct colors: %s" % (len(ex) if ex else ">65536"))
    if ex: print("   top: %s" % sorted(ex,reverse=True)[:5])
