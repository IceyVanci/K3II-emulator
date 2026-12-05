# -*- coding: utf-8 -*-
# AF：几何填充例程 0x02832Bxx —— 看 -8 是怎么算出来的。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
marks = [(0x02832B60, 'w +0x0C = 0'), (0x02832B58, 'w +0x10 = 4'),
         (0x02832B68, 'w +0x14 = 0'), (0x02832B70, 'w +0x18 = -8'),
         (0x02832B78, 'w +0x04'), (0x02832B80, 'w +0x06'),
         (0x02832B88, 'w +0x00'), (0x02832B90, 'w +0x02'),
         (0x02832B98, 'w +0x08'), (0x02832BA0, 'w +0x09')]
mdict = dict(marks)
print('== 0x02832AF0-0x02832BF0 ==')
off = 0x02832AF0 - BASE
for ins in md.disasm(data[off:off + 0x100], 0x02832AF0):
    tag = mdict.get(ins.address)
    sfx = ('   <<< ' + tag) if tag else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, sfx))
