
"""按新理解渲染字形：每字节 4 像素 2bpp，每行 6 字节（24 像素宽）。"""
import sys, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
TBL=0x029E1170; DATA=0x029E1314
def glyph(ch):
    i=ord(ch)-0x20
    o=u32(TBL+i*4); o2=u32(TBL+(i+1)*4)
    return IMG[DATA-BASE+o:DATA-BASE+o2]
def png(path,w,h,px):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,0,0,0,0)
    dat=b"".join(b"\x00"+bytes(p) for p in px)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))
SAMPLE="PENTAX"
CW=24; RH=6
maxrows=0
imgs=[]
for ch in SAMPLE:
    g=glyph(ch)
    rows=[]
    for i in range(0,len(g)-RH+1,RH):
        chunkb=g[i:i+RH]
        px=[]
        for b in chunkb:
            for k in (6,4,2,0):
                px.append(0 if ((b>>k)&3)==0 else 255)
        rows.append(px)
    imgs.append(rows)
    maxrows=max(maxrows,len(rows))
    print("字符 %s: %d 字节 -> %d 行"%(ch,len(g),len(rows)))
H=maxrows
W=CW*len(SAMPLE)
canvas=[[255]*W for _ in range(H)]
for gi,rows in enumerate(imgs):
    for y,px in enumerate(rows):
        for x in range(CW):
            if px[x]: canvas[y][gi*CW+x]=0
png("_analysis/font_try2.png",W,H,canvas)
print("已写 _analysis/font_try2.png  (%dx%d)"%(W,H))
