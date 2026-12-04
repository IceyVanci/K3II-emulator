
"""字库：表 0x029E1170 是字形偏移表，数据基址 0x029E1314（表 + 0x1a4）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
TBL=0x029E1170; DATA=0x029E1314
def off_of(ch):
    return u32(TBL+(ord(ch)-0x20)*4)
for ch in ("A","B","a","0","M","W"):
    o=off_of(ch); o2=off_of(chr(ord(ch)+1))
    n=o2-o
    d=IMG[DATA-BASE+o:DATA-BASE+o+min(n,48)]
    print("字形 '%s': 偏移 0x%X 长度 %d  数据: %s"%(ch,o,n,d.hex(" ")))
print("")
print("0x20..0x86 偏移范围 0x%X..0x%X"%(off_of(" "),off_of(chr(0x86))))
print("表项 103 个，表尾 0x%08X，数据基址 0x%08X，间隔 0x%X"%(TBL+103*4,DATA,DATA-(TBL+103*4)))
print("")
# 0x029E1314 起前 64 字节
print("数据区开头 64 字节:", IMG[DATA-BASE:DATA-BASE+64].hex(" "))
# 另一个候选 0x029E399C 也看看
print("0x029E399C 开头 32 字节:", IMG[0x029E399C-BASE:0x029E399C-BASE+32].hex(" "))
