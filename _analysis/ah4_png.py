import sys, struct
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from PIL import Image
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=1_140_000_000)
dev=[d for d in c.router.devices if d.name=="blk20a8"][0]
mem=bytes(dev.mem)
W,H=512,368; N=W*H
words=list(struct.unpack("<%dI"%N, mem[:N*4]))
def save(order, path):
    b=bytearray(N*3)
    j=0
    for w in words:
        r=(w>>16)&0xFF; g=(w>>8)&0xFF; bl=w&0xFF
        if order=="bgr": r,g,bl = bl,g,r
        b[j]=r; b[j+1]=g; b[j+2]=bl; j+=3
    im=Image.frombytes("RGB",(W,H),bytes(b))
    im.save(path)
    cols=im.getcolors(300000)
    print("%s saved; distinct colors=%s" % (path, len(cols) if cols else ">300000"))
    if cols: print("   top5:", sorted(cols,reverse=True)[:5])
save("rgb","_analysis/fb_rgb.png")
save("bgr","_analysis/fb_bgr.png")
print("nonzero words: %d / %d (%.1f%%)" % (sum(1 for w in words if w), N, 100.0*sum(1 for w in words if w)/N))
