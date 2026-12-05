# -*- coding: utf-8 -*-
# M3-H2: examine 0x0270C35C and its neighbourhood (appears in the creation stack).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x0270C330-0x0270C3E0 ==')
off = 0x0270C330 - BASE
for ins in md.disasm(data[off:off + 0xB0], 0x0270C330):
    mk = ''
    if ins.address == 0x0270C35C: mk = '   <<< seen on creation stack'
    if ins.address == 0x0270C3CC: mk = '   <<< factory (known earlier)'
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
