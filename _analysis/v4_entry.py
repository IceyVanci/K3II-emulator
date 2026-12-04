# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print('=' * 72); print(label); print('=' * 72)
    off = lo - BASE
    n = 0
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print('   （数据）')
    print('')
dump(0x02151978, 0x02151A28, '初始化完成后的入口 0x02151978')
dump(0x021518A0, 0x02151900, '同区的 0x021518A0')
