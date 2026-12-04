# -*- coding: utf-8 -*-
# T-17：假设 H-MMU-1 —— 第二核开了 MMU，0x40008120 是个**虚拟地址**。
#       如果 0x40000000 映射到镜像基址 0x02000000，那 0x40008120 -> 0x02008120。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for va, note in ((0x40008120, '跳过去的那个地址'),
                 (0x400060F8, '描述符里的另一个 DRAM 地址'),
                 (0x40000000, '低端')):
    pa = va - 0x3E000000
    print('== 虚拟 0x%08X（%s）-> 物理 0x%08X ==' % (va, note, pa))
    off = pa - BASE
    if not (0 <= off < len(data) - 0x40):
        print('   超出镜像'); print(''); continue
    n = 0
    for ins in md.disasm(data[off:off+0x40], pa):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
    if n == 0: print('   （不是 ARM 代码）')
    print('')
print('== 换个偏移试试：看看 0x02008120 附近本来是什么 ==')
off = 0x02008120 - BASE
n = 0
for ins in md.disasm(data[off:off+0x40], 0x02008120):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); n += 1
if n == 0: print('   （不是 ARM 代码）')
