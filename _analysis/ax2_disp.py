import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def strings(a,n):
    seg=IMG[a-BASE:a-BASE+n]
    print("=== strings @0x%08X len 0x%X ===" % (a,n))
    for m in re.finditer(rb"[ -~]{4,}", seg):
        s=m.group().decode("ascii","replace")
        print("   0x%08X  %s" % (a+m.start(), s))
strings(0x02710000,0x4000)
