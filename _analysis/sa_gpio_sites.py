
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
img = open("_analysis/p0_image.bin","rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(lo, hi, label):
    print("=== %s  0x%08X..0x%08X ===" % (label, lo, hi))
    off = lo - BASE
    for i in md.disasm(img[off:off+(hi-lo)], lo):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
    print()
dis(0x025CA5B0, 0x025CA5F0, "caller of window-0 setter 0x2703B3C")
dis(0x028645D0, 0x02864600, "caller of window-0 setter 0x2703B3C")
dis(0x02518FB0, 0x02518FE0, "caller of window-1 setter 0x2703C6C")
print()
print("=== hexdump of 5 requested descriptors (0x48 bytes each) ===")
LO = 0x40B1C000
buf = open("_analysis/sa_gpio_tab.bin","rb").read()
for obj in (0x40B1E490, 0x40B1E520, 0x40B1E568, 0x40B1E5F8, 0x40B20BF0):
    print("  0x%08X:" % obj)
    d = buf[obj-LO:obj-LO+0x48]
    for i in range(0, 0x48, 16):
        c = d[i:i+16]
        print("    +%02X  %s" % (i, " ".join("%02X"%b for b in c)))
