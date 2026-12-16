import struct, sys, re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
BASE=0x02000000; data=open(IMG,'rb').read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
cs=[0x02510934,0x02510948,0x0251095C,0x02510970,0x02510984,0x02510998,0x025109AC,0x02520E68,0x02520E8C,0x0255F464,0x0255F474,0x0255F6E0,0x0255F9A8,0x0255F9C0,0x0255FAB0,0x0255FAC4,0x02560318,0x02560328,0x025604BC,0x025604D4,0x0256967C,0x026175B8,0x02622304,0x02636C10,0x02636C30,0x02648DB4,0x026F1A8C,0x026F1AA4,0x026F2588,0x026F4F60,0x026F6A5C,0x026F8BE0,0x026F95A0,0x026F96C8,0x027BED24,0x02861098,0x0286AF4C,0x0286C2B8,0x028B87B0,0x028B9CBC]
for c in cs:
    ins=list(md.disasm(data[c-0x40-BASE:c-BASE], c-0x40))
    for i in reversed(ins):
        if re.match(r'r1,', i.op_str) and i.mnemonic not in ('cmp','cmn','tst','teq','bx','blx'):
            print('%08X %-7s %s' % (c, i.mnemonic, i.op_str)); break
