# -*- coding: utf-8 -*-
# R3：0x0212A580 与 0x0212C99C 到底是什么指令写的 +0x1C？（我的静态扫描可能漏了寄存器偏移形式）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def around(a, label):
    lo = a - 0x18; hi = a + 0x18
    print('== %s 0x%08X 附近 ==' % (label, a))
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        mk = '   <<<' if ins.address == a else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
    print('')
around(0x0212A580, '表 A 的 +0x1C 写')
around(0x0212C99C, '表 B 的 +0x1C 写')
