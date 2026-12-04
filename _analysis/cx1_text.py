
"""再查一次：镜像里到底有没有可读文本（ASCII / UTF-16 / Shift-JIS 日文）。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
print("镜像大小 0x%X"%len(IMG))
# 1) ASCII 可打印串 >= 8
pat=re.compile(rb"[\x20-\x7e]{8,}")
hits=[(m.start(),m.group()) for m in pat.finditer(IMG)]
print("ASCII 可打印串(>=8) 共 %d 条"%len(hits))
words=collections.Counter()
for off,s in hits:
    for w in re.findall(rb"[A-Za-z]{4,}", s):
        words[w.lower()]+=1
print("最常见的英文词（前 20）：")
for w,n in words.most_common(20):
    print("   %-14s %d"%(w.decode('latin1'),n))
print("")
# 2) 找菜单类关键词
kw=[b"MENU",b"menu",b"Menu",b"OK",b"CANCEL",b"Cancel",b"PLAY",b"INFO",b"AF",b"ISO",
    b"WB",b"AE",b"SHUTTER",b"APERTURE",b"DRIVE",b"FLASH",b"LIVE",b"VIEW",b"SETUP"]
for k in kw:
    n=IMG.count(k)
    if n: print("   关键词 %-10s 出现 %d 次"%(k.decode(),n))
print("")
# 3) UTF-16LE ASCII
pat16=re.compile(rb"(?:[\x20-\x7e]\x00){6,}")
h16=[(m.start(),m.group()) for m in pat16.finditer(IMG)]
print("UTF-16LE 可读串(>=6) 共 %d 条"%len(h16))
for off,s in h16[:8]:
    print("   0x%08X  %s"%(BASE+off,s.decode('utf-16le','replace')[:60]))
# 4) Shift-JIS 日文（0x82-0x83 前导字节）
sj=0
for i in range(len(IMG)-1):
    b=IMG[i]
    if 0x81<=b<=0x9F or 0xE0<=b<=0xEF:
        b2=IMG[i+1]
        if (0x40<=b2<=0x7E) or (0x80<=b2<=0xFC): sj+=1
print("Shift-JIS 双字节候选数: %d"%sj)
