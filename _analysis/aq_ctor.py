# -*- coding: utf-8 -*-
# AQ：模式对象的构造填充 0x0281C07C..0x0281C0F8 —— +0x20 是被算成 0 的，还是本来就该是 0？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x0281C040-0x0281C120 ==')
off = 0x0281C040 - BASE
for ins in md.disasm(data[off:off + 0xE0], 0x0281C040):
    tag = ''
    if ins.address == 0x0281C0D0: tag = '   <<< 写 +0x20 (=0)'
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, tag))
