import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dump(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for k in range(0,n,16):
        b=IMG[a-BASE+k:a-BASE+k+16]
        print("   %08X: %s |%s|" % (a+k," ".join("%02x"%x for x in b),"".join(chr(x) if 32<=x<127 else "." for x in b)))
dump(0x022ED620,0x90,"around the Root string")
def strings(a,n):
    seg=IMG[a-BASE:a-BASE+n]
    print("--- strings in range ---")
    for m in re.finditer(rb"[ -~]{4,}", seg):
        print("   0x%08X  %s" % (a+m.start(), m.group().decode("ascii","replace")))
strings(0x022ED400,0x400)
