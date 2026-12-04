
import struct, collections
LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return struct.unpack_from("<I", buf, o)[0]

def single_bit(m): return m and (m & (m-1)) == 0 and m <= 0x80

rows = []
for a in range(LO, LO+len(buf), 4):
    v = W(a)
    if v is None or not (0xD0002000 <= v < 0xD0003000): continue
    obj = a - 0x14
    m = W(obj+0x24)
    if single_bit(m): rows.append((obj, v, m))
rows.sort()

print("i   obj        +00(vt)   +04(idx) +08       +0C      +10       +14       +18       +1C       +20       +24(mask) +28")
for i,(obj,reg,mask) in enumerate(rows):
    print("%3d %08X %08X %8d %08X %08X %08X %08X %08X %08X %08X %02X %08X" % (
        i, obj, W(obj+0), W(obj+4), W(obj+8), W(obj+0xC), W(obj+0x10), W(obj+0x14),
        W(obj+0x18), W(obj+0x1C), W(obj+0x20), mask, W(obj+0x28)))

print()
print("=== distinct values per field ===")
for off in (0,4,8,0xC,0x10,0x14,0x18,0x1C,0x20,0x24,0x28):
    vals = [W(o+off) for o,_,_ in rows]
    c = collections.Counter(vals)
    print("+0x%02X  distinct=%3d  top: %s" % (off, len(c), ", ".join("%08X x%d"%(k,v) for k,v in c.most_common(4))))
