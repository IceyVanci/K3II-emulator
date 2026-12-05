# -*- coding: utf-8 -*-
# S3-a：0x024F41A8 里那个「写 8 个寄存器 + 门铃」的循环，以及真正的上传调用点 0x024F48EC。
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
dump(0x024F4B30, 0x024F4C00, '观测到的 8 寄存器 + 门铃循环')
dump(0x024F4860, 0x024F4900, '真正的上传调用点 0x024F48EC')
