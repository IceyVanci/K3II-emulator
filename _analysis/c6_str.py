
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
def strings(minlen=8):
    out=[]
    i=0; cur=None
    while i < SIZE:
        c = img[i]
        if 0x20 <= c < 0x7F or c in (0x09,0x0A,0x0D):
            if cur is None: cur=[BASE+i,[]]
            cur[1].append(chr(c))
        else:
            if cur is not None:
                s="".join(cur[1])
                if len(s)>=minlen: out.append((cur[0],s))
                cur=None
        i+=1
    if cur is not None:
        s="".join(cur[1])
        if len(s)>=minlen: out.append((cur[0],s))
    return out
S = strings(6)
STR = dict(S)
def str_at(a):
    for x,s in S:
        if x <= a < x+len(s)+1: return s
    return None
# words equal to a given value (candidate literal pools / vtable slots)
def word_hits(v):
    b = struct.pack("<I", v); out=[]; i=0
    while True:
        i = img.find(b, i)
        if i<0: break
        if i%4==0: out.append(BASE+i)
        i+=1
    return out
print("== literal-pool hits for table entries ==")
for v in (0x029DCFD4, 0x029DCFEC, 0x029DCFE0):
    print("  %08X -> %s" % (v, " ".join("%08X"%x for x in word_hits(v))))
print()
print("== strings containing Driver / Image / Dee ==")
for a,s in S:
    if ("Driver" in s) or ("Dee" in s) or ("MultiImage" in s):
        print("  %08X  %s" % (a, s.strip()[:110]))
