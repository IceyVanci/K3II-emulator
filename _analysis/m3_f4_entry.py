# -*- coding: utf-8 -*-
# M3-F4: find the real entry of the object-create routine (scan back for a prologue).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x0212A400-0x0212A540 (looking for the real prologue) ==')
off = 0x0212A400 - BASE
for ins in md.disasm(data[off:off + 0x140], 0x0212A400):
    mark = ''
    if ins.mnemonic == 'push' and 'lr' in ins.op_str:
        mark = '   <<< possible prologue'
    if ins.address in (0x0212A544, 0x0212A558, 0x0212A580):
        mark = '   <<< writes seen here'
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mark))
