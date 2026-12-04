import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
from PIL import Image
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
W,H=512,368; N=W*H
for base,tag in ((0x40C20000,"c2"),(0x40C23000,"c23"),(0x40C33000,"c33"),(0x40B10000,"b1")):
    try: b=bytes(uc.mem_read(base,N))
    except Exception as e:
        print(tag,"read fail",e); continue
    nz=sum(1 for x in b if x)
    im=Image.frombytes("L",(W,H),b)
    p="_analysis/dram_%s_gray.png" % tag
    im.save(p)
    cols=im.getcolors(256)
    print("%s 0x%08X: nonzero %d/%d (%.1f%%), distinct grays=%s -> %s" % (tag,base,nz,N,100.0*nz/N,len(cols) if cols else ">256",p))
