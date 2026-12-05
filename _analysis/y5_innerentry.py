# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
LO, HI = 0x024F4B30, 0x024F4B70
hits = []
for o in range(0, N - 4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0E000000) != 0x0A000000: continue
    site = BASE + o
    imm = w & 0xFFFFFF
    if imm & 0x800000: imm -= 0x1000000
    tgt = (site + 8 + (imm << 2)) & 0xFFFFFFFF
    if LO <= tgt < HI:
        kind = 'bl' if (w & 0x0F000000) == 0x0B000000 else 'b'
        hits.append((site, kind, tgt))
print('跳到 [0x%08X, 0x%08X) 的指令 %d 条：' % (LO, HI, len(hits)))
for a, k, t in hits[:20]:
    print('   站点 0x%08X  %-3s -> 0x%08X' % (a, k, t))
print('')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('0x024F41A8 函数里的向后跳转（循环）：')
LO2, HI2 = 0x024F41A8, 0x024F52A0
off = LO2 - BASE
n = 0
for ins in md.disasm(data[off:off + (HI2 - LO2)], LO2):
    if not ins.mnemonic.startswith('b'): continue
    op = ins.op_str.strip()
    if not op.startswith('#'): continue
    try: tgt = int(op[1:], 16)
    except Exception: continue
    if tgt < ins.address:
        print('   0x%08X  %-8s -> 0x%08X' % (ins.address, ins.mnemonic, tgt))
        n += 1
        if n > 14: break
