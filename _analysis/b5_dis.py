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
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x0213C400, 30, '0x0213C400（启动时执行 1 次）')
dump(0x022E7CEC, 22, '0x022E7CEC（启动时执行 1 次）')
