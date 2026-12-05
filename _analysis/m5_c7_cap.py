# -*- coding: utf-8 -*-
# M5-C7：0x024F342C 附近（疑似设置容量/模式）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for i in md.disasm(img[0x024F33C0-BASE:0x024F34B0-BASE], 0x024F33C0):
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
