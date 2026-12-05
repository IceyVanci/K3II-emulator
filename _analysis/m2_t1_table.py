# -*- coding: utf-8 -*-
# M2-T1: A9 SVC dispatcher table.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
def img32(a):
    off = a - BASE
    if 0 <= off <= len(data) - 4:
        return int.from_bytes(data[off:off + 4], 'little')
    return None
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== dispatcher entry 0x020B4EC0-0x020B4EE0 ==')
off = 0x020B4EC0 - BASE
for ins in md.disasm(data[off:off+0x20], 0x020B4EC0):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
lit = 0x020B4ED0 + 0x2DC
val = img32(lit)
print('')
print('pool at 0x%08X = 0x%08X' % (lit, val or 0))
if val:
    print('dispatch table at 0x%08X:' % val)
    for k in range(6):
        t = img32(val + k * 4)
        print('   [%d] = 0x%08X' % (k, t or 0))
