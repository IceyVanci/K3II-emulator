
import struct, collections
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return struct.unpack_from("<I", buf, o)[0]
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()

def single_bit(m): return m and (m & (m-1)) == 0 and m <= 0x80
rows = []
for a in range(LO, LO+len(buf), 4):
    v = W(a)
    if v is None or not (0xD0002000 <= v < 0xD0003000): continue
    obj = a - 0x14
    m = W(obj+0x24)
    if single_bit(m): rows.append((obj, v, m))

print("=== coverage of ALL 18 dwords across 165 descriptors ===")
for off in range(0, 0x48, 4):
    vals = [W(o+off) for o,_,_ in rows if W(o+off) is not None]
    nz = [v for v in vals if v]
    print("  +0x%02X  nonzero=%3d/165  distinct=%3d  sample=%s" % (
        off, len(nz), len(set(vals)), ["%08X"%v for v in sorted(set(vals))[:6]]))

print()
print("=== the 8 pins of 0xD0002108 (obj, +04 num, +10..+20 banks, +24 mask, +28 sem, +2C..+44) ===")
for obj, reg, m in rows:
    if reg != 0xD0002108: continue
    print("  obj=0x%08X num=%3d mask=0x%02X banks=%08X %08X %08X %08X %08X sem=%08X 2C..=%s" % (
        obj, W(obj+4), m, W(obj+0x10), W(obj+0x14), W(obj+0x18), W(obj+0x1C), W(obj+0x20),
        W(obj+0x28), " ".join("%08X"%W(obj+o) for o in (0x2C,0x30,0x34,0x38,0x3C,0x40,0x44))))
print()
print("=== the 1 pin of 0xD0002174 ===")
for obj, reg, m in rows:
    if reg != 0xD0002174: continue
    print("  obj=0x%08X num=%3d mask=0x%02X banks=%08X %08X %08X %08X %08X sem=%08X 2C..=%s" % (
        obj, W(obj+4), m, W(obj+0x10), W(obj+0x14), W(obj+0x18), W(obj+0x1C), W(obj+0x20),
        W(obj+0x28), " ".join("%08X"%W(obj+o) for o in (0x2C,0x30,0x34,0x38,0x3C,0x40,0x44))))

print()
print("=== semaphore pointer -> group index mapping ===")
byreg = {}
for obj, reg, m in rows:
    byreg.setdefault(reg, [W(obj+0x28), set(), 0])
    byreg[reg][1].add(m)
for reg in sorted(byreg):
    sem, masks, _ = byreg[reg]
    gi = (reg - 0xD0002100)//4
    pred = 0x40479534 + 8*gi if sem else None
    print("  0x%08X  grp=%2d  sem=%08X  pred=%s  bits=%s" % (
        reg, gi, sem, ("%08X"%pred) if pred else "NULL", ",".join(str(mm.bit_length()-1) for mm in sorted(masks))))

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(lo, hi, label):
    print()
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
dis(0x027071C0, 0x02707260, "pin registry 0x27071D8 / 0x2707220")
print()
print("pool literal at 0x0256B550 = %08X" % struct.unpack_from("<I", img, 0x0256B550-BASE)[0])
