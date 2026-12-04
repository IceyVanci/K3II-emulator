# -*- coding: utf-8 -*-
# W-10：槽 18 / 19 是**唯一靠超时周期性醒来**的任务（等待对象=0、掩码=0）。
#       它们很可能是 UI/呈现泵。看它们的真实 run 方法在做什么。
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
dump(0x0259F664, 28, '槽19 真实 run（0x0259F818 剥壳后）')
dump(0x0251C860, 28, '槽18 真实 run（0x0251C968 剥壳后）')
