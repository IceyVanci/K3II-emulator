import re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG=r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE=0x02000000; d=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
s=0x0285EBC0; e=0x0285FF80
for i in md.disasm(d[s-BASE:e-BASE], s):
    if '0x21' in i.op_str or '0x22' in i.op_str or '0x20' in i.op_str or '0x24' in i.op_str:
        print('%08X  %-7s %s'%(i.address,i.mnemonic,i.op_str))
