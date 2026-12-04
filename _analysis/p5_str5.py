import re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def dumpstr(lo,hi,label):
    print("=== %s ===" % label)
    for m in re.finditer(rb"[\x20-\x7e]{5,}", img[lo-BASE:hi-BASE]):
        print("  0x%08X  %s" % (lo+m.start(), m.group().decode('latin1')[:110]))
    print()
dumpstr(0x02759600,0x0275B200,"MMC/SD class region strings")
