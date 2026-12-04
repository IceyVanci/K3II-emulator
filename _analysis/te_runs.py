# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a, label in ((0x0275313C, '槽67 run (vtable[2])'),
                 (0x02799D84, '槽65 run'),
                 (0x02714E1C, '槽66 run')):
    print('=' * 72)
    print('%s = 0x%08X' % (label, a))
    print('=' * 72)
    off = a - BASE
    n = 0
    for ins in md.disasm(data[off:off+0xA0], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
        n += 1
    if n == 0: print('   （不是 ARM 代码）')
    print('')
