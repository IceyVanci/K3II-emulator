# -*- coding: utf-8 -*-
# M3-E2: scan for code that moves handle 105/106/107 and calls an event-posting wrapper.
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
WRAPS = (0x0212A6E0, 0x0214D2D8, 0x0214E030, 0x02150F60, 0x02150F78, 0x02150FF0)
TARGETS = (105, 106, 107)
def is_bl(w): return (w & 0x0F000000) == 0x0B000000
def bl_target(site, w):
    return (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
def mov_imm(w):
    # mov rD,#imm  (0xE3A0xxxx) or movw (0xE30Fxxxx)
    if (w & 0x0FE00000) == 0x03A00000:
        rd = (w >> 12) & 0xF
        imm = w & 0xFF
        rot = ((w >> 8) & 0xF) * 2
        val = ((imm >> rot) | (imm << (32 - rot))) & 0xFFFFFFFF if rot else imm
        return (rd, val & 0xFFFFFFFF)
    if (w & 0x0FF00000) == 0x03000000:
        rd = (w >> 12) & 0xF
        imm16 = ((w >> 4) & 0xF000) | (w & 0xFFF)
        return (rd, imm16 & 0xFFFFFFFF)
    return None
found = []
for o in range(0, N - 4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if not is_bl(w): continue
    site = BASE + o
    tgt = bl_target(site, w)
    if tgt not in WRAPS: continue
    for k in range(1, 9):
        o2 = o - 4 * k
        if o2 < 0: break
        w2 = int.from_bytes(data[o2:o2+4], 'little')
        mi = mov_imm(w2)
        if mi and mi[1] in TARGETS:
            found.append((BASE + o2, mi[0], mi[1], site, tgt))
            break
print('hits: %d' % len(found))
for a, rd, val, site, tgt in found[:40]:
    print('   mov r%d,#%d at 0x%08X  ->  bl 0x%08X at 0x%08X' % (rd, val, a, tgt, site))
