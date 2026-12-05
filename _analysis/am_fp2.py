# -*- coding: utf-8 -*-
# AM：0x02752074 里对 fp 的所有写入（fp 才是那个 -8）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
LO, HI = 0x02752074, 0x02752488
off = LO - BASE
writes = []
for ins in md.disasm(data[off:off + (HI - LO)], LO):
    op = ins.op_str
    if ins.mnemonic in ('mov', 'add', 'sub', 'ldr', 'and', 'orr', 'movs') and op.startswith('fp,'):
        writes.append((ins.address, ins.mnemonic, op))
    elif ins.mnemonic == 'pop':
        pass
print('函数 0x02752074 内对 fp 的写入：')
for a, m, op in writes:
    print('   0x%08X  %-8s %s' % (a, m, op))
print('')
print('最后三次写入的上下文：')
for a, m, op in writes[-3:]:
    lo2 = a - 24
    off2 = lo2 - BASE
    print('   --- 0x%08X ---' % a)
    for ins in md.disasm(data[off2:off2 + 40], lo2):
        mk = '  <<<' if ins.address == a else ''
        print('      0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
