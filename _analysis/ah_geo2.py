# -*- coding: utf-8 -*-
# AH：0x02752074 里填几何的那一段（LR 0x027523E8..0x02752464）
import sys, os
std = sys.stdout
std.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x027523C0-0x027524A0 ==')
off = 0x027523C0 - BASE
for ins in md.disasm(data[off:off + 0xE0], 0x027523C0):
    tag = ''
    if 0x027523E0 <= ins.address <= 0x02752470: tag = '   <<< 填几何'
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, tag))
