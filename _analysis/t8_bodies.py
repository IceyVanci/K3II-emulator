# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
TARGETS = [(73, 0x02A59450), (65, 0x02A61A7C), (66, 0x02A73134), (67, 0x02A68AB4),
           (2, 0x02A58FD0), (1, 0x02558024)]
for slot, a in TARGETS:
    print('== 槽 %d 任务体 0x%08X ==' % (slot, a))
    off = a - BASE
    if not (0 <= off < len(data) - 0x60):
        print('   不在镜像范围内'); print(''); continue
    n = 0
    for ins in md.disasm(data[off:off+0x60], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
        n += 1
    if n == 0: print('   （不是 ARM 代码）')
    print('')
