# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print('=' * 70); print('%s 0x%08X' % (label, lo)); print('=' * 70)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x02753040, 0x027530B0, '槽 67 路径最后执行的一段')
