# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
for a0, a1, title in ((0x026261A0, 0x02626260, '调用 open() 的现场 A'),
                      (0x02666C20, 0x02666D10, '调用 open()/configure() 的现场 B')):
    print('=== %s [%08X,%08X) ===' % (title, a0, a1))
    for i in md.disasm(img[a0-BASE:a1-BASE], a0):
        if i.id == 0: continue
        print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
    print()
