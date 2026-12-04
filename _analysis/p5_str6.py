import re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def ds(lo,hi):
    for m in re.finditer(rb"[\x20-\x7e]{4,}", img[lo-BASE:hi-BASE]):
        print("   0x%08X  %s" % (lo+m.start(), m.group().decode('latin1')[:110]))
print("=== strings 0x0200C000..0x02010000 (loader area) ===")
ds(0x0200C000,0x02010000)
