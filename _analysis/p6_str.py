
import re, struct
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
print("len",hex(len(IMG)))
def strings(buf, minlen=3):
    return [(m.start(), m.group()) for m in re.finditer(rb"[\x20-\x7e]{%d,}"%minlen, buf)]
# 1) all strings containing lvds (case-insens)
hits=[]
for off,s in strings(IMG,3):
    if b"lvds" in s.lower():
        hits.append((off,s))
print("lvds-string hits:",len(hits))
for off,s in hits:
    print(hex(BASE+off), "0x%08X"%off, repr(s.decode('latin1'))[:160])
