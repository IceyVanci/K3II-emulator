# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a, label in ((0x020B4EC4, 'SVC 分派器'), (0x020B4E80, '上游'), (0x020B4D60, '更上游')):
    print('=' * 70)
    print('%s 0x%08X' % (label, a))
    print('=' * 70)
    off = a - BASE
    n = 0
    for ins in md.disasm(data[off:off+0x80], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print('   （不是代码）')
    print('')
