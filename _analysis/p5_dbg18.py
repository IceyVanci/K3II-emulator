import re
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
def cov(lo,hi):
    n=sum(1 for a in range(lo,hi,4) if ex(a)); return n
for lo,hi,l in [(0x0256F700,0x0256FC00,"0xC600 accessor lib"),(0x0256D000,0x0256DA40,"0x0256D transport"),
                (0x0274F000,0x02752000,"SD vtables region"),(0x02753000,0x02760000,"SD class impl"),
                (0x0200F000,0x02010000,"loader flash-update strs"),(0x025C0000,0x025D0000,"0xD0014000 thunks"),
                (0x02544000,0x02550000,"0x30018000 user")]:
    print("  %-28s %08X..%08X executed words=%d" % (l,lo,hi,cov(lo,hi)))
print()
def ds(lo,hi):
    for m in re.finditer(rb"[\x20-\x7e]{5,}", img[lo-BASE:hi-BASE]):
        print("   0x%08X  %s" % (lo+m.start(), m.group().decode('latin1')[:100]))
print("=== strings 0x0256F000..0x02572000 (near 0xC600 accessor) ===")
ds(0x0256F000,0x02572000)
