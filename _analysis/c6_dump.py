
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000; SIZE = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def w(a):
    if a < BASE or a+4 > BASE+SIZE: return None
    return struct.unpack_from("<I", img, a-BASE)[0]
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
def word_hits(v):
    b = struct.pack("<I", v); out=[]; i=0
    while True:
        i = img.find(b, i)
        if i<0: break
        if i%4==0: out.append(BASE+i)
        i+=1
    return out
print("== word hits for vtables / handles ==")
for v in (0x02A656C8, 0x02A656D0, 0x02A656C0, 0x029DCFD4):
    hs = word_hits(v)
    print("  %08X -> %s" % (v, " ".join("%08X"%x for x in hs[:10])))
print()
def dis(start, n, label=""):
    print("--- %s %08X ---" % (label, start))
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    print("\n".join(out)); print()
    return [x for x in out]
dis(0x02741460, 78, "user of table 029DCFD4")
