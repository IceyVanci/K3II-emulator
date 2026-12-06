import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
print('=== 0x0209CC20-0x0209CD00（折叠 mode2/3 收尾 + 发送）===')
for i in md.disasm(img[0x0209CC20-BASE:0x0209CD00-BASE], 0x0209CC20):
    if i.id == 0: continue
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
