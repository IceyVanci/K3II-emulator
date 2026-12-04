
LO = 0x40900000
buf = open("_analysis/sa_gpio_hi.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return int.from_bytes(buf[o:o+4], "little")
print("=== sibling-class pin objects (18 dwords) ===")
for obj in (0x40B20E78, 0x40B212C0, 0x40B2F8D0, 0x40B2F8F0):
    ws = [W(obj+4*i) for i in range(18)]
    print("  0x%08X: %s" % (obj, " ".join("%08X"%(w if w is not None else 0) for w in ws)))
