# -*- coding: utf-8 -*-
# M5-I2：谁写模块状态 0x4041E878 的 +0x0C（以及各自的 API 入口）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
SITES = [0x024F3128, 0x024F31D0, 0x024F32F0, 0x024F3474, 0x024F34BC,
         0x024F35DC, 0x024F3684, 0x024F36E8, 0x024F3E2C, 0x024F4044,
         0x024F4050, 0x024F4144, 0x024F41A8, 0x024F4ABC, 0x024F4C7C,
         0x024F4D14, 0x024F4F78]
print('=== 各槽使用点附近有没有写 [+0xC] ===')
for site in SITES:
    a0 = max(BASE, site - 0x40)
    seen = []
    for i in md.disasm(img[a0-BASE:site+0x120-BASE], a0):
        if i.id == 0: continue
        if i.mnemonic.startswith('str') and '#0xc]' in i.op_str:
            seen.append((i.address, i.mnemonic, i.op_str))
        if i.mnemonic in ('str', 'strb') and '#0xC]' in i.op_str:
            seen.append((i.address, i.mnemonic, i.op_str))
    print('  %08X: %s' % (site, ('; '.join('%08X %s %s' % s for s in seen[:4]) if seen else '-')))
