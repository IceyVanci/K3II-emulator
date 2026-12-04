
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")
for a in (0x024B9150, 0x024B914C, 0x024B9154, 0x024B8534+8+0xC14):
    print("[0x%08X] = 0x%08X" % (a, W(a)))
# 0x024B8534 的 ldr r2,[pc,#0xc14]: pc = 0x024B853C -> 0x024B853C+0xC14
print("base for +0x20 : 0x%08X" % W(0x024B853C + 0xC14))
print("base for +0x24 : 0x%08X" % W(0x024B8550 + 8 + 0xBF8))
