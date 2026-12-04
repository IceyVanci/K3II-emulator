
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N=len(img)//4
words = struct.unpack_from("<%dI"%N, img, 0)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("== literals in [0x404A7A00,0x404A7B00) ==")
for i,w_ in enumerate(words):
    if 0x404A7A00 <= w_ < 0x404A7B00:
        print("  %08X: %08X" % (BASE+i*4, w_))
print()
print("== code near 0x022ECD24 (real syscall dispatcher) ==")
for i in md.disasm(img[0x022ECD24-BASE:0x022ECD24-BASE+0x120], 0x022ECD24):
    print("  %08X  %08X  %-8s %s" % (i.address, struct.unpack_from("<I",img,i.address-BASE)[0], i.mnemonic, i.op_str))
