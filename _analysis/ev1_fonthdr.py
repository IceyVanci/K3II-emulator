
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
print("=== 0x029E12F0..0x029E1330（表尾与数据头之间）===")
for a in range(0x029E12F0,0x029E1330,4):
    print("   0x%08X = 0x%08X   bytes: %s"%(a,u32(a),IMG[a-BASE:a-BASE+4].hex(" ")))
print("")
print("=== 数据区前 0x60 字节 ===")
print(IMG[0x029E1314-BASE:0x029E1314-BASE+0x60].hex(" "))
print("")
# 逐个字形看前几个字节
TBL=0x029E1170; DATA=0x029E1314
print("=== 各字形前 8 字节 + 长度 ===")
for ch in " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    i=ord(ch)-0x20
    o=u32(TBL+i*4); o2=u32(TBL+(i+1)*4)
    d=IMG[DATA-BASE+o:DATA-BASE+o2]
    print("   '%s' len=%3d  head=%s"%(ch,len(d),d[:8].hex(" ")))
