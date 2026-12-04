# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for lo, hi, label in ((0x020B9158, 0x020B91D0, '读 0x4000811C 的地方'),
                      (0x020386E0, 0x020387A0, '读 0x40008140 的地方')):
    print('=' * 72)
    print('%s (方向：0x%08X-0x%08X)' % (label, lo, hi))
    print('=' * 72)
    off = lo - BASE
    n = 0
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print('   （数据）')
    print('')
