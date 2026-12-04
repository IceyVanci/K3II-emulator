# -*- coding: utf-8 -*-
# W-13：槽 69 的真实 run（0x0262C4F4 是 thunk，真身 0x0262B59C）在做什么？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(a, n, label):
    print('=' * 72); print('%s 0x%08X' % (label, a)); print('=' * 72)
    off = a - BASE
    cnt = 0
    for ins in md.disasm(data[off:off+4*n], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); cnt += 1
    if cnt == 0: print('   （数据）')
    print('')
dump(0x0262B59C, 30, '槽69 真实 run')
