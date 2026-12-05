# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(a0,a1,title,lim=70):
    print('=== %s [%08X,%08X) ===' % (title,a0,a1))
    n=0
    for i in md.disasm(img[a0-BASE:a1-BASE], a0):
        print('  %08X  %-8s %s' % (i.address,i.mnemonic,i.op_str))
        n+=1
        if n>=lim: print('   ...'); break
dump(0x027B1638, 0x027B1750, '真等待者 0x027B1638')
dump(0x024FABF0, 0x024FAC10, '尾调用 0x024FABF0')
