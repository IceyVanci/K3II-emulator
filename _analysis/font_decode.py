
"""font_decode.py —— 按 0x0282A940 的命令表解码字形（完整实现）。

命令表（从反汇编逐条读出）：
  0x03 -> 3 个 0x00
  0x0C -> 6 个 0x00       （一整行）
  0x0F -> 12 个 0x00      （两行）
  0xF0 -> 2 个 0x00
  0xC0 -> 3 个 0x55
  0xF3 -> 2 个 0x55
  0xCC -> 3 个 0xAA
  0xFC -> 2 个 0xAA
  0x33 -> 从 (当前-3) 复制 3 字节
  0x3C -> 从 (当前-6) 复制 2 字节
  0x3F -> 从 (当前-6) 复制 3 字节
  0xC3 -> 从 (当前-6) 复制 6 字节
  0xCF -> 从 (当前-6) 复制 6 字节
  0xFF -> 从 (当前-6) 复制 12 字节
  其它 -> 字面像素字节（4 个 2bpp 像素）
布局：每行 6 字节 = 24 像素，最多 48 行。
"""
import sys, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
TBL=0x029E1170; DATA=0x029E1314
def glyph(ch):
    i=ord(ch)-0x20
    o=u32(TBL+i*4); o2=u32(TBL+(i+1)*4)
    return IMG[DATA-BASE+o:DATA-BASE+o2]
ROWB=6
def decode(ch, maxrows=48):
    g=glyph(ch)
    buf=bytearray()
    i=0
    def rep(off,n):
        for _ in range(n):
            src=len(buf)-off
            buf.append(buf[src] if 0<=src<len(buf) else 0)
    while i<len(g) and len(buf)<ROWB*maxrows:
        b=g[i]; i+=1
        if b==0x03: buf += b"\x00"*3
        elif b==0x0C: buf += b"\x00"*6
        elif b==0x0F: buf += b"\x00"*12
        elif b==0xF0: buf += b"\x00"*2
        elif b==0xC0: buf += b"\x55"*3
        elif b==0xF3: buf += b"\x55"*2
        elif b==0xCC: buf += b"\xAA"*3
        elif b==0xFC: buf += b"\xAA"*2
        elif b==0x33: rep(3,3)
        elif b==0x3C: rep(6,2)
        elif b==0x3F: rep(6,3)
        elif b==0xC3: rep(6,6)
        elif b==0xCF: rep(6,6)
        elif b==0xFF: rep(6,12)
        else: buf.append(b)
    rows=[]
    for r in range(0,len(buf)-ROWB+1,ROWB):
        px=[]
        for byte in buf[r:r+ROWB]:
            for sh in (6,4,2,0):
                px.append((byte>>sh)&3)
        rows.append(px)
    return rows
def png(path,w,h,px):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,0,0,0,0)
    dat=b"".join(b"\x00"+bytes(r) for r in px)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))
if __name__=="__main__":
    SAMPLE="PENTAX K-3 II"
    imgs=[decode(c) for c in SAMPLE]
    H=max(len(r) for r in imgs)
    W=24*len(SAMPLE)
    canvas=[[255]*W for _ in range(H)]
    for gi,rows in enumerate(imgs):
        for y,px in enumerate(rows):
            for x in range(24):
                canvas[y][gi*24+x]= 255-(px[x]*85)
    png("_analysis/font_decoded.png",W,H,canvas)
    for c,r in zip(SAMPLE,imgs):
        print("  '%s' -> %d 行"%(c,len(r)))
    print("已写 _analysis/font_decoded.png (%dx%d)"%(W,H))
