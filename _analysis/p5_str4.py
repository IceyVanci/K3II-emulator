import re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def dumpstr(lo,hi,label):
    print("=== %s  0x%08X..0x%08X ===" % (label,lo,hi))
    for m in re.finditer(rb"[\x20-\x7e]{4,}", img[lo-BASE:hi-BASE]):
        print("  0x%08X  %s" % (lo+m.start(), m.group().decode('latin1')[:100]))
    print()
dumpstr(0x0271F280,0x0271F480,"MBR/BPB dump labels")
dumpstr(0x02731200,0x02731600,"SDIO card info labels")
