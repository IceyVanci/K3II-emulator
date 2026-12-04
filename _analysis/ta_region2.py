# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
def stats(lo, hi, label):
    push = 0; bl = 0; total = 0; zero = 0
    for a in range(lo, hi, 4):
        o = a - BASE
        if o + 4 > len(data): break
        w = int.from_bytes(data[o:o+4], 'little')
        total += 1
        if w == 0: zero += 1
        if (w & 0xFFFF0000) == 0xE92D0000: push += 1
        if (w & 0x0F000000) == 0x0B000000: bl += 1
    print('%-26s 共%6d字 push=%5d(%4.1f%%) bl=%5d(%4.1f%%) 零=%5d(%4.1f%%)'
          % (label, total, push, 100.0*push/total, bl, 100.0*bl/total, zero, 100.0*zero/total))
stats(0x02800000, 0x02820000, '0x02800000-0x02820000')
stats(0x02820000, 0x02840000, '0x02820000-0x02840000')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a in (0x0281FD18, 0x0281FD08, 0x0282097C):
    print('')
    print('== 0x%08X ==' % a)
    off = a - BASE
    n = 0
    for ins in md.disasm(data[off:off+0x40], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print('   （不是 ARM 代码）')
