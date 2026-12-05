# -*- coding: utf-8 -*-
# Y1：读 0x024F41A8 里通往层上传调用点 0x024F48EC 的那一段（往前 0x200 字节）。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(lo, hi, label):
    print('== %s 0x%08X-0x%08X ==' % (label, lo, hi))
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        mk = '   <<< 层上传调用' if ins.address == 0x024F48EC else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
    print('')
dump(0x024F4790, 0x024F4900, '通往 0x024F48EC 的一段')
