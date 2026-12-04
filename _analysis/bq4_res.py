
"""镜像里有没有"外部资源分区/字库/语言表"的线索？"""
import re, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
kws=[b"font",b"Font",b"FONT",b"romfs",b"ROMFS",b"assets",b"resource",b"Resource",
     b"language",b"Language",b"LANGUAGE",b"message",b"Message",b"glyph",b"Glyph",
     b"unicode",b"Unicode",b"UTF-16",b"sjis",b"SJIS",b"ShiftJIS",b"codepage",b"CodePage"]
print("%-12s %s"%("关键词","次数"))
for k in kws:
    n=IMG.count(k)
    if n: print("%-12s %d"%(k.decode(),n))
print("")
print("=== font / language / resource 的上下文样本 ===")
def around(a,pre=40,post=70):
    o=a-BASE
    return re.sub(rb"[^ -~]", b".", IMG[max(0,o-pre):o+post]).decode("ascii")
for k in (b"font",b"Font",b"language",b"Language",b"resource",b"Resource"):
    i=0; cnt=0
    while cnt<3:
        j=IMG.find(k,i)
        if j<0: break
        print("  %-10s 0x%08X  …%s…"%(k.decode(),BASE+j,around(BASE+j)))
        i=j+1; cnt+=1
