import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def strings(a,n,tag):
    seg=IMG[a-BASE:a-BASE+n]
    print("=== %s @0x%08X ===" % (tag,a))
    for m in re.finditer(rb"[ -~]{5,}", seg):
        print("   0x%08X  %s" % (a+m.start(), m.group().decode("ascii","backslashreplace")))
strings(0x02470000,0x1800,"SwitchTest / Icon region")
