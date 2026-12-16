import sys,re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG=r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'; BASE=0x02000000
d=open(IMG,'rb').read(); md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
for c in [0x02024338,0x02024354,0x02024F80,0x02025444,0x02026304,0x02077614,0x02077694,0x02078A90,0x02078F14,0x0207A170,0x0207A284]:
    ins=list(md.disasm(d[c-0x18-BASE:c-BASE], c-0x18))
    print('%08X: '%c + ' ; '.join('%s %s'%(i.mnemonic,i.op_str) for i in ins))
