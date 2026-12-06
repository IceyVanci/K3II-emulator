# -*- coding: utf-8 -*-
# M5-H4：显示驱动 vtable（RAM 0x40A1D180，26 项）各函数都 bl 到哪 —— 谁调 init/setmode
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
ENTRIES = [0x024FD358, 0x024FD400, 0x024FD4A8, 0x024FD550, 0x024FD5F8,
           0x024FD6A0, 0x024FD740, 0x024FD7E0, 0x024FD888, 0x024FD9C4,
           0x024FDA6C, 0x024FDB14, 0x024FDBB4, 0x024FDC5C, 0x024FDD04,
           0x024FDDAC, 0x024FDE54, 0x024FDEFC, 0x024FDFA4, 0x024FE04C,
           0x024FE0F4, 0x024FE19C, 0x024FE23C, 0x024FE2E4, 0x024FE38C,
           0x024FE534]
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) != 0xEB000000: continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE+o)
    return out
for t in (0x024F3100, 0x024F320C):
    cs = callers(t)
    print('bl -> %08X : %d 处 %s' % (t, len(cs), ' '.join('%08X'%c for c in cs[:10])))
print()
print('=== vtable 各函数体内的 bl 目标（只列 0x024Fxxxx 与少量外部）===')
for idx, e in enumerate(ENTRIES):
    tgts = []
    n = 0
    for i in md.disasm(img[e-BASE:e-BASE+0x300], e):
        n += 1
        if n > 90: break
        if i.mnemonic in ('bl', 'blx') and i.op_str.startswith('#'):
            try: v = int(i.op_str[1:], 16)
            except Exception: continue
            tgts.append(v)
    print('  [%2d] %08X -> %s' % (idx, e, ' '.join('%08X'%t for t in tgts[:12]) or '-'))
