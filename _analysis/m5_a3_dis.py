# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
def dump(a0, a1, title):
    print('=== %s  [%08X,%08X) ===' % (title, a0, a1))
    try:
        from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
        md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
        code = img[a0-BASE:a1-BASE]
        for i in md.disasm(code, a0):
            print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
    except ImportError:
        print('  (no capstone)')
dump(0x024F4B60, 0x024F4C20, 'poll/trigger 循环')
