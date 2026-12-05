# -*- coding: utf-8 -*-
# M2-W1: what is svc#3 handler (table[3] = 0x020B4EF4)?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for lo, n, label in ((0x020B4EF4, 24, 'svc#3 handler'), (0x020B4F04, 12, 'svc#4 handler'),
                     (0x020B4F78, 20, 'svc#1 handler')):
    print('== %s 0x%08X ==' % (label, lo))
    off = lo - BASE
    for ins in md.disasm(data[off:off + 4 * n], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
