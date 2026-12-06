import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
for a0, a1 in ((0x024F3D2C, 0x024F3D80), (0x024F3DC0, 0x024F3DE8)):
    print('=== %08X ===' % a0)
    for i in md.disasm(img[a0-BASE:a1-BASE], a0):
        if i.id == 0: continue
        print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
    print()
