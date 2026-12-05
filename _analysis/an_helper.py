# -*- coding: utf-8 -*-
# AN：0x02712C44(a, b) —— 它返回了 -8。它到底算什么？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x02712C44 ==')
off = 0x02712C44 - BASE
for ins in md.disasm(data[off:off + 0x50], 0x02712C44):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
print('')
print('== 0x02712D08 / 0x02712D2C / 0x02712D38（同一族）==')
for a in (0x02712D08, 0x02712D2C, 0x02712D38):
    off = a - BASE
    for ins in md.disasm(data[off:off + 16], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
