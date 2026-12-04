
"""尝试解码字形：按 0xcf 切行、半字节交替空白/填充，渲染几个字形看是否像字母。"""
import sys, zlib, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
TBL=0x029E1170; DATA=0x029E1314
def glyph(ch):
    i=(ord(ch)-0x20)
    o=u32(TBL+i*4); o2=u32(TBL+(i+1)*4)
    return IMG[DATA-BASE+o:DATA-BASE+o2]
for ch in ("A","B","H","I"):
    g=glyph(ch)
    print("字形 %s (%d 字节): %s"%(ch,len(g),g.hex(" ")))
    rows=[]
    cur=[]
    for b in g:
        if b==0xcf:
            rows.append(cur); cur=[]
        else:
            cur.append(b)
    if cur: rows.append(cur)
    print("   按 0xcf 切分得到 %d 段"%len(rows))
    for k,r in enumerate(rows[:8]):
        nib=[]
        for b in r:
            nib.append(b>>4); nib.append(b&0xF)
        print("     段%d: %s"%(k," ".join("%X"%n for n in nib)))
    print("")
