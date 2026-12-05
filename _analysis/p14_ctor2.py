# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, n, label):
    print('=' * 70); print('%s 0x%08X' % (label, lo)); print('=' * 70)
    off = lo - BASE
    for ins in md.disasm(data[off:off + 4 * n], lo):
        mk = '   <<< 把 +0x10 清成 0' if ins.address == 0x02751F64 else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
    print('')
dump(0x02751F50, 20, '构造函数：写 +0x10 = 0 的那一句')
