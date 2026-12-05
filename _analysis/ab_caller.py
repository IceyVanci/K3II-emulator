# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
marks = [(0x02795794, 'write +0x00'), (0x027957A0, 'write +0x01'),
         (0x027957AC, 'write +0x04'), (0x027957B8, 'write +0x08'),
         (0x027957C4, 'write +0x0C'), (0x027957D8, 'write +0x10 = -8'),
         (0x027957F8, 'call upload API')]
mdict = dict(marks)
print('== 0x02795764 area ==')
off = 0x02795764 - BASE
for ins in md.disasm(data[off:off + 0x100], 0x02795764):
    tag = mdict.get(ins.address)
    suffix = ('   <<< ' + tag) if tag else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, suffix))
