import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for pat in (b"SwitchTest", b"Icon ID", b"HandleInitialFocus", b"Dessin", b"CopyrightInfo"):
    out=[]; i=IMG.find(pat)
    while i>=0 and len(out)<8:
        out.append(BASE+i); i=IMG.find(pat,i+1)
    print("%-20s at %s" % (pat.decode(),[hex(x) for x in out]))
print("")
def strings(a,n,tag):
    seg=IMG[a-BASE:a-BASE+n]
    print("=== %s @0x%08X ===" % (tag,a))
    for m in re.finditer(rb"[ -~]{5,}", seg):
        print("   0x%08X  %s" % (a+m.start(), m.group().decode("ascii","backslashreplace")))
i=IMG.find(b"SwitchTest")
if i>=0:
    strings(BASE+i-0x200,0x500,"around SwitchTest")
