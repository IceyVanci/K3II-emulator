
LO = 0x40900000
buf = open("_analysis/sa_gpio_hi.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return int.from_bytes(buf[o:o+4], "little")
for obj in (0x40B21278, 0x40B20E78, 0x40B1DFC8):
    ws = [W(obj+4*i) for i in range(18)]
    print("0x%08X: %s" % (obj, " ".join("%08X"%(w if w is not None else 0) for w in ws)))
print()
print("sentinel 0x40B1DFC8 +0x10=%08X +0x14=%08X" % (W(0x40B1DFD8), W(0x40B1DFDC)))
print("node 0x40A06E08 (last per sentinel prev): +0x40=%08X +0x44=%08X" % (W(0x40A06E48), W(0x40A06E4C)))
