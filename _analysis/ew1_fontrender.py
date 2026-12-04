
"""尝试把字形渲染出来：按 cf 分行、每行半字节当交替游程（白黑交替），导出 PNG 看效果。"""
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
def png(path,w,h,rows):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,0,0,0,0)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))
SAMPLE="PENTAX"
CELL_W=32; CELL_H=48
img=[[255]*(CELL_W*len(SAMPLE)) for _ in range(CELL_H)]
for gi,ch in enumerate(SAMPLE):
    g=glyph(ch)
    rows=[]; cur=[]
    for b in g:
        if b==0xcf: rows.append(cur); cur=[]
        else: cur.append(b)
    if cur: rows.append(cur)
    print("字符 %s: %d 行"%(ch,len(rows)))
    for y,row in enumerate(rows[:CELL_H]):
        # 半字节交替游程：白-黑-白-黑...
        x=gi*CELL_W; black=False
        for b in row:
            for nib in (b>>4, b&0xF):
                for _ in range(nib):
                    if 0<=x<CELL_W*(gi+1) and black: img[y][x]=0
                    x+=1
png("_analysis/font_try1.png", CELL_W*len(SAMPLE), CELL_H, [bytes(r) for r in img])
print("已写 _analysis/font_try1.png")
