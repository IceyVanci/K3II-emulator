IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for a,n,tag in ((0x02000000,0x100,"reset vector + early header"),(0x02000100,0xA0,"header strings")):
    print("=== %s @0x%08X ===" % (tag,a))
    for k in range(0,n,16):
        b=IMG[a-BASE+k:a-BASE+k+16]
        print("   %08X: %s |%s|" % (a+k," ".join("%02x"%x for x in b),"".join(chr(x) if 32<=x<127 else "." for x in b)))
