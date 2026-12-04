
import struct, collections

LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o + 4 > len(buf): return None
    return struct.unpack_from("<I", buf, o)[0]

# 1) find all dwords in gpio window
hits = []
for a in range(LO, LO + len(buf), 4):
    v = W(a)
    if v is not None and 0xD0002000 <= v < 0xD0003000:
        hits.append((a, v))
print("dwords in 0xD0002000..0xD0002FFF: %d" % len(hits))

def single_bit(m):
    return m and (m & (m-1)) == 0 and m <= 0x80

descs = []
for a, v in hits:
    obj = a - 0x14
    m = W(obj + 0x24)
    if m is None: continue
    if single_bit(m):
        descs.append((obj, v, m))
print("descriptor candidates (obj=addr-0x14, mask single-bit): %d" % len(descs))
objs = sorted(o for o,_,_ in descs)
print("obj range: 0x%08X .. 0x%08X" % (objs[0], objs[-1]))
# contiguous?
gaps = [(objs[i], objs[i+1]) for i in range(len(objs)-1) if objs[i+1]-objs[i] != 0x48]
print("non-0x48 gaps: %d -> %s" % (len(gaps), ["%08X->%08X" % g for g in gaps[:10]]))
print("expected end if contiguous: 0x%08X" % (objs[0] + 0x48*165))

print()
print("=== 16 dwords of the 5 requested descriptors ===")
for obj in [0x40B1E490, 0x40B1E520, 0x40B1E568, 0x40B1E5F8, 0x40B20BF0]:
    print("--- descriptor @ 0x%08X ---" % obj)
    for i in range(16):
        a = obj + 4*i
        v = W(a)
        print("   +0x%02X (%08X) = %08X" % (4*i, a, v if v is not None else 0))
    print()
