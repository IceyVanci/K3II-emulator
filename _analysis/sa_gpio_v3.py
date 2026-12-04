
import struct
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
seen = []
for obj, reg, m in rows:
    if reg not in [r for r,_,_ in seen]: seen.append((reg, W(obj+0x28), None))
print("reg        off   sem         2C-bit-index")
for reg, sem, _ in seen:
    off = reg - 0xD0002100
    k = (sem - 0x40479534)//8 if sem else None
    print("  %08X 0x%02X  %08X  k=%s" % (reg, off, sem or 0, k))
sems = sorted({s for _, s, _ in seen if s})
print()
print("sorted sems:", ["%08X"%s for s in sems])
print("as k:", [(s-0x40479534)//8 for s in sems])
