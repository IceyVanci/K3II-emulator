# -*- coding: utf-8 -*-
# M5-B4：找 bl 调用点（谁调 pump / 谁调 0x024F4F78）+ 反汇编 0x024F4F78
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) != 0xEB000000: continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        pc = BASE + o + 8
        if (pc + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE + o)
    return out
for t in (0x024F4ABC, 0x024F4D14, 0x024F4F78, 0x024F41A8, 0x024F366C):
    cs = callers(t)
    print('bl -> %08X : %d 处 %s' % (t, len(cs), ' '.join('%08X'%c for c in cs[:12])))
print('=== 0x024F4F78 反汇编 ===')
n = 0
for i in md.disasm(img[0x024F4F78-BASE:0x024F5120-BASE], 0x024F4F78):
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
    n += 1
    if n >= 120: print('  ...'); break
