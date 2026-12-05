# -*- coding: utf-8 -*-
# M3-M1: disassemble the keypad sampling function at image 0x020DAF38.
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== image 0x020DAF38 (blob 0x010026D8) ==')
off = 0x020DAF38 - BASE
for ins in md.disasm(data[off:off + 0x80], 0x020DAF38):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
