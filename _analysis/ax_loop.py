# -*- coding: utf-8 -*-
# AX: disassemble around the write loop at 0x02122A44 (encl is unreliable here).
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x021229C0-0x02122B00 ==')
off = 0x021229C0 - BASE
for ins in md.disasm(data[off:off + 0x140], 0x021229C0):
    mk = '   <<< writes here' if ins.address == 0x02122A44 else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
