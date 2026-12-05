# -*- coding: utf-8 -*-
# M3-D2: identify the exact call site that invokes the wake core (lr = 0x0215203C).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
def raw(a, n=4):
    off = a - BASE
    return data[off:off + n]
for a in (0x02152030, 0x02152034, 0x02152038, 0x0215203C):
    b = raw(a)
    print('0x%08X: %s  word=0x%08X' % (a, b.hex(), int.from_bytes(b, 'little')))
print('')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== decode 0x02152028..0x02152044 ==')
off = 0x02152028 - BASE
for ins in md.disasm(data[off:off + 0x20], 0x02152028):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
print('')
w = int.from_bytes(raw(0x02152038), 'little')
if (w & 0x0F000000) == 0x0B000000:
    imm = w & 0xFFFFFF
    if imm & 0x800000: imm -= 0x1000000
    print('0x02152038 is a BL -> target 0x%08X' % ((0x02152038 + 8 + (imm << 2)) & 0xFFFFFFFF))
else:
    print('0x02152038 is NOT a BL (word=0x%08X)' % w)
