# -*- coding: utf-8 -*-
# M2-N2b：0x020B5100-0x020B51C0 —— 谁把 lr 设成 0x40008120 并跳进 DRAM？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
marks = {0x020B5134: 'lr 在这里变成 0x40008120', 0x020B5138: '之后 lr=0x40008120',
         0x020B5158: '记录的最后一处', 0x020B4EC4: 'SVC 入口'}
print('== 0x020B4EC0-0x020B4EE0（SVC 入口一段）==')
off = 0x020B4EC0 - BASE
for ins in md.disasm(data[off:off + 0x20], 0x020B4EC0):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
print('')
print('== 0x020B5100-0x020B51C0 ==')
off = 0x020B5100 - BASE
for ins in md.disasm(data[off:off + 0xC0], 0x020B5100):
    tag = marks.get(ins.address)
    sfx = ('   <<< ' + tag) if tag else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, sfx))
