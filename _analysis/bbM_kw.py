
import re, collections
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
KW=[b"IMAGE QUALITY",b"WHITE BALANCE",b"AF MODE",b"DRIVE MODE",b"LIVE VIEW",b"LvStart",b"Menu",
    b"MENU",b"IQ ",b"D-RANGE",b"HDR",b"RAW",b"Bracketing",b"Shooting",b"Playback",b"SETUP"]
for kw in KW:
    hits=[]
    i=0
    while True:
        j=IMG.find(kw,i)
        if j<0: break
        hits.append(BASE+j); i=j+1
    if hits:
        byregion=collections.Counter(("0x%02Xxxxx"%(h>>16)) for h in hits)
        print("%-16s %4d hits   %s"%(kw.decode(),len(hits),dict(byregion.most_common(6))))
        print("        first: %s"%", ".join("0x%08X"%h for h in hits[:6]))
    else:
        print("%-16s 0"%kw.decode())
