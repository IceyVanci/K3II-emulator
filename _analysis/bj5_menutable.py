import sys
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def w(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def s(a, n=40):
    o=a-BASE
    raw=IMG[o:o+n]
    return raw.split(b"\x00")[0].decode("ascii","replace")
print("=== menu table @0x02A5C180..0x02A5C240 ===")
for a in range(0x02A5C180,0x02A5C240,4):
    v=w(a)
    tag=""
    if 0x02800000<=v<0x02900000: tag="  str %r" % s(v)
    elif 0x02000000<=v<0x03000000: tag="  code/data 0x%08X" % v
    print("   %08X: %08X%s" % (a,v,tag))
