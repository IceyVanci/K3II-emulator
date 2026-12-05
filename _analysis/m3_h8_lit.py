# -*- coding: utf-8 -*-
# M3-H8: which instruction loads the literal at 0x024F21B8 (= 0x40484708)?
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
pool = 0x024F21B8
refs = []
for k in range(1, 900):
    a = pool - k * 4
    if a < BASE: break
    w = int.from_bytes(data[a-BASE:a-BASE+4], 'little')
    if (w & 0x0F7F0000) != 0x051F0000: continue
    imm = w & 0xFFF
    tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
    if tgt == pool: refs.append((a, (w >> 12) & 0xF))
print('loaders of pool 0x%08X: %s' % (pool, [('0x%08X' % a, 'r%d' % r) for a, r in refs]))
for a, rd in refs[:3]:
    lo = a - 0x40
    off = lo - BASE
    print('')
    print('== context around 0x%08X ==' % a)
    for ins in md.disasm(data[off:off + 0x60], lo):
        mk = '   <<< loads 0x40484708' if ins.address == a else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
