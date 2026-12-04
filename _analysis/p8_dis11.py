import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
print("raw words:")
for a in range(0x02616024, 0x026160D0, 4):
    print("  %08X = %08X" % (a, W(a)))
print()
print("=== disasm from 0x02616028 (skipdata) ===")
for i in md.disasm(img[0x02616028-BASE: 0x02616028-BASE+0xAC], 0x02616028):
    print("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
