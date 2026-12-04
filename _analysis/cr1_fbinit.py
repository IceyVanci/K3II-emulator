
"""检查点里的帧缓冲本来是什么样（区分：固件画的 vs 我们跑出来的）。"""
import sys, collections, zlib, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
W,H=512,368
raw=bytes(uc.mem_read(0x20A00000,W*H*4))
vals=collections.Counter()
for i in range(0,len(raw),4):
    vals[int.from_bytes(raw[i:i+4],"little")]+=1
print("检查点时帧缓冲去重颜色数:",len(vals))
for v,n in vals.most_common(6):
    print("   0x%08X  %d 像素"%(v,n))
def png(path,w,h,rows):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,2,0,0,0)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))
rows=[]
for y in range(H):
    line=bytearray(); base=y*W*4
    for x in range(W):
        b0,b1,b2,b3=raw[base+x*4:base+x*4+4]
        line+=bytes((b0,b1,b2))
    rows.append(bytes(line))
png("_analysis/fb_at_checkpoint.png",W,H,rows)
print("已写 _analysis/fb_at_checkpoint.png")
