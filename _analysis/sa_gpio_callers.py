
import struct, sys
from array import array
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
words = array("I")
words.frombytes(img[:len(img)//4*4])
if sys.byteorder != "little": words.byteswap()
N = len(words)

def callers(target):
    out = []
    for i in range(N):
        w = words[i]
        # BL: cond != 0xF, bits 27..24 == 0b1011
        if (w & 0x0F000000) == 0x0B000000:
            imm = w & 0x00FFFFFF
            if imm & 0x00800000: imm -= 0x01000000
            a = BASE + 4*i
            if a + 8 + (imm << 2) == target: out.append((a, "BL"))
        elif (w & 0xFE000000) == 0xFA000000:   # BLX imm
            imm = w & 0x00FFFFFF
            if imm & 0x00800000: imm -= 0x01000000
            a = BASE + 4*i
            if a + 8 + (imm << 2) + ((w >> 24) & 1) == target: out.append((a, "BLX"))
    return out

for t in (0x02703A34, 0x02703A18, 0x02703B3C, 0x02703C6C, 0x0256B480, 0x0256B4DC, 0x0252C050, 0x0252C0CC, 0x0252C080):
    r = callers(t)
    print("callers of 0x%08X : %d  %s" % (t, len(r), ["%s@%08X"%(k,a) for a,k in r[:24]]))
