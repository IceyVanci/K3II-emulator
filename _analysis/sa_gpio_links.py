
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
def W(a):
    o = a - LO
    if o < 0 or o+4 > len(buf): return None
    return struct.unpack_from("<I", buf, o)[0]
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
def IW(a):
    o = a - BASE
    return struct.unpack_from("<I", img, o)[0] if 0 <= o and o+4 <= len(img) else None

def single_bit(m): return m and (m & (m-1)) == 0 and m <= 0x80
rows = []
for a in range(LO, LO+len(buf), 4):
    v = W(a)
    if v is None or not (0xD0002000 <= v < 0xD0003000): continue
    obj = a - 0x14
    m = W(obj+0x24)
    if single_bit(m): rows.append((obj, v, m))

print("=== +0x40 / +0x44 pattern check ===")
bad40 = [(o, W(o+0x40)) for o,_,_ in rows if W(o+0x40) != o + 0x88]
bad44 = [(o, W(o+0x44)) for o,_,_ in rows if W(o+0x44) != o - 7]
print("  +0x40 == obj+0x88 for all?  violations=%d %s" % (len(bad40), ["%08X:%08X"%b for b in bad40[:5]]))
print("  +0x44 == obj-7     for all?  violations=%d %s" % (len(bad44), ["%08X:%08X"%b for b in bad44[:5]]))
print("  first obj=0x%08X  +0x40=0x%08X  +0x44=0x%08X" % (rows[0][0], W(rows[0][0]+0x40), W(rows[0][0]+0x44)))
print("  last  obj=0x%08X  +0x40=0x%08X  +0x44=0x%08X" % (rows[-1][0], W(rows[-1][0]+0x40), W(rows[-1][0]+0x44)))

print()
print("=== memory BEFORE the table: 0x40B1DF00..0x40B1E020 (words, nonzero only) ===")
for a in range(0x40B1DF00, 0x40B1E020, 4):
    v = W(a)
    if v:
        print("  %08X = %08X" % (a, v))
print()
print("=== raw 0x40B1DFF0..0x40B1E020 ===")
for a in range(0x40B1DFF0, 0x40B1E024, 4):
    print("  %08X = %08X" % (a, W(a)))

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(lo, hi, label):
    print()
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
print()
print("pool 0x027072D4 = %08X   (pin-manager singleton pointer)" % IW(0x027072D4))
print("pool 0x027072CC = %08X" % IW(0x027072CC))
dis(0x02707220, 0x027072A0, "pin manager register pin")
print()
print("=== base-class vtable 0x02A589F0..0x02A58A40 ===")
for a in range(0x02A589F0, 0x02A58A40, 4):
    w = IW(a); tag = "  <-- image ptr" if 0x02000000 <= w < 0x0300F000 else ""
    print("  %08X = %08X%s" % (a, w, tag))
