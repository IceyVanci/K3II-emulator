# -*- coding: utf-8 -*-
# AI：0x02752074 开头 —— fp（= -8）是从哪来的？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x02752074 开头 60 条 ==')
off = 0x02752074 - BASE
for ins in md.disasm(data[off:off + 4 * 60], 0x02752074):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
