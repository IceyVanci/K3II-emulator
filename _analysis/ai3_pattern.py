import sys
sys.path.insert(0,".")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dump(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for k in range(0,n,16):
        b=IMG[a-BASE+k:a-BASE+k+16]
        print("   %08X: %s  |%s|" % (a+k," ".join("%02x"%x for x in b),"".join(chr(x) if 32<=x<127 else "." for x in b)))
dump(0x0201AB20,0x80,"magenta pattern region")
dump(0x02009120,0x60,"other color region")
