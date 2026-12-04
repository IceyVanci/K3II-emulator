import re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
def ds(lo,hi):
    out=[]
    for m in re.finditer(rb"[\x20-\x7e]{6,}", img[lo-BASE:hi-BASE]):
        out.append("   0x%08X  %s" % (lo+m.start(), m.group().decode('latin1')[:90]))
    print("\n".join(out[:25]))
print("=== strings 0x02820000..0x02826000 (0x30070000 users) ===")
ds(0x02820000,0x02826000)
print()
print("=== strings 0x02544000..0x02547000 (0x30018000 users) ===")
ds(0x02544000,0x02547000)
