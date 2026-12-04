
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
N=len(img)//4
words = struct.unpack_from("<%dI"%N, img, 0)

print("== vector table 0x02000000 ==")
for i in range(8):
    w = struct.unpack_from("<I", img, i*4)[0]
    lit = struct.unpack_from("<I", img, 0x20 + i*4)[0]
    print("  vec%d: %08X  ldr pc,[pc,#0x18] ; lit@%08X = %08X" % (i, w, BASE+0x20+i*4, lit))

print()
print("== occurrences of syscall selector family ==")
for v in (0x804B0100,0x804D0400,0x804E0200,0x804B0000,0x804D0000,0x804E0000):
    hits=[BASE+i*4 for i,w in enumerate(words) if w==v]
    print("  %08X : %d  %s" % (v, len(hits), " ".join("%08X"%h for h in hits[:20])))

print()
print("== all literals 0x804B01xx / 0x804D04xx counts ==")
from collections import Counter
c1=Counter(); c2=Counter()
for i,w in enumerate(words):
    if (w>>16)==0x804B: c1[w]+=1
    if (w>>16)==0x804D: c2[w]+=1
print("  0x804Bxxxx distinct:", len(c1), "top:", c1.most_common(12))
print("  0x804Dxxxx distinct:", len(c2), "top:", c2.most_common(12))
