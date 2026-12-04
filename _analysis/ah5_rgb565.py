import sys, struct
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from PIL import Image
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=1_140_000_000)
dev=[d for d in c.router.devices if d.name=="blk20a8"][0]
mem=bytes(dev.mem)
W,H=512,368; N=W*H; BPP2=N*2
for tag,off in (("buf0",0),("buf1",BPP2)):
    raw=mem[off:off+BPP2]
    if len(raw)<BPP2:
        print(tag,"too short"); continue
    px=struct.unpack("<%dH"%N, raw)
    b=bytearray(N*3); j=0
    for v in px:
        r=((v>>11)&0x1F)*255//31; g=((v>>5)&0x3F)*255//63; bl=(v&0x1F)*255//31
        b[j]=r; b[j+1]=g; b[j+2]=bl; j+=3
    im=Image.frombytes("RGB",(W,H),bytes(b))
    p="_analysis/fb565_%s.png" % tag
    im.save(p)
    cols=im.getcolors(300000)
    nzv=sum(1 for v in px if v)
    print("%s: nonzero px %d/%d (%.1f%%), colors=%s" % (tag,nzv,N,100.0*nzv/N, len(cols) if cols else ">300000"))
    if cols: print("   top5:", sorted(cols,reverse=True)[:5])
