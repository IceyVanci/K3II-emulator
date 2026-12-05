# -*- coding: utf-8 -*-
# AP：找模式对象 +0x20 的 setter（getter 是 0x02834300 = ldrh [r0,#0x20]）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('== 0x02834200-0x02834400 里写 [rX,#0x20] 的指令 ==')
LO, HI = 0x02834200, 0x02834400
off = LO - BASE
found = 0
for ins in md.disasm(data[off:off + (HI - LO)], LO):
    if ins.mnemonic.startswith('str') and '#0x20]' in ins.op_str:
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
        found += 1
if not found: print('   （没有）')
print('')
print('== 该区间里的 setter 家族（str/strh/strb r1,[r0,#imm]）==')
off = LO - BASE
for ins in md.disasm(data[off:off + (HI - LO)], LO):
    if ins.mnemonic in ('str', 'strh', 'strb') and ins.op_str.startswith('r1, [r0'):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
