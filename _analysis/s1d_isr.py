# -*- coding: utf-8 -*-
# S1-d：0x022E7CEC / 0x022E7DAC 在异常/中断区，看它们是什么。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print('=' * 70); print('%s 0x%08X-0x%08X' % (label, lo, hi)); print('=' * 70)
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x022E7B20, 0x022E7BC0, '0x022E7B2C 附近')
dump(0x022E7C80, 0x022E7DE0, '0x022E7CEC / 0x022E7DAC 附近')
