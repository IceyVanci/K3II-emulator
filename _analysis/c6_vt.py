
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
SIZE = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def w(a): return struct.unpack_from("<I", img, a-BASE)[0]
def dis(start, n, label=""):
    print("--- %s %08X ---" % (label, start))
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    print("\n".join(out)); print()
    return out
def word_hits(v):
    b = struct.pack("<I", v); out=[]; i=0
    while True:
        i = img.find(b, i)
        if i<0: break
        if i%4==0: out.append(BASE+i)
        i+=1
    return out
def strings(minlen=6):
    out=[]; i=0; cur=None
    while i < SIZE:
        c = img[i]
        if 0x20 <= c < 0x7F:
            if cur is None: cur=[BASE+i,[]]
            cur[1].append(chr(c))
        else:
            if cur is not None:
                s="".join(cur[1])
                if len(s)>=minlen: out.append((cur[0],s))
                cur=None
        i+=1
    return out
S = strings(6)
def str_at(a):
    for x,s in S:
        if x <= a < x+len(s): return s
    return None
print("== vtable/literal hits for key functions ==")
for t in (0x0256D99C, 0x0256D9DC, 0x0256FB7C, 0x0256FBD4, 0x02570A44, 0x02570A74, 0x02570A8C, 0x0256FB94):
    hs = word_hits(t)
    print("  %08X -> %s" % (t, " ".join("%08X"%x for x in hs[:12])))
print()
dis(0x02741580, 40, "code loading 0x029DCFD4")
print("strings around 0x02741500:")
for a,s in S:
    if 0x02741300 <= a <= 0x02741800:
        print("  %08X  %s" % (a, s[:120]))
