# -*- coding: utf-8 -*-
# M5-H1：找 movw/movt 构造出来的函数地址（bl 与字面量都没有时，ARMv7 常用这条路）
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
TARGETS = {0x024F3100: 'display init', 0x024F320C: 'display setmode',
           0x024F4ABC: 'pump', 0x024F4D14: 'layer_upload', 0x024F41A8: 'drv_upload'}
def imm16_movw(w):
    return ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
n = len(img) - 4
hits = []
pending = {}
for o in range(0, n, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0xFFF00000) == 0xE3000000:          # movw
        rd = (w >> 12) & 0xF
        pending[rd] = (imm16_movw(w), BASE + o)
        continue
    if (w & 0xFFF00000) == 0xE3400000:          # movt
        rd = (w >> 12) & 0xF
        if rd in pending:
            lo, at = pending.pop(rd)
            val = (imm16_movw(w) << 16) | lo
            if val in TARGETS:
                hits.append((at, BASE + o, val, TARGETS[val]))
        continue
    for rd in list(pending):
        pending[rd] = pending[rd]
print('=== movw/movt 命中 ===')
if not hits:
    print('  0 处')
for at, at2, val, name in hits:
    print('  %08X + %08X -> %08X  (%s)' % (at, at2, val, name))
print()
print('=== 全镜像里 movw/movt 构造出的 0x024Fxxxx 地址（前 40）===')
found = []
pending = {}
for o in range(0, n, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0xFFF00000) == 0xE3000000:
        pending[(w >> 12) & 0xF] = (imm16_movw(w), BASE + o)
        continue
    if (w & 0xFFF00000) == 0xE3400000:
        rd = (w >> 12) & 0xF
        if rd in pending:
            lo, at = pending.pop(rd)
            val = (imm16_movw(w) << 16) | lo
            if 0x024F0000 <= val < 0x02500000:
                found.append((at, val))
        continue
for at, val in found[:40]:
    print('  %08X -> %08X' % (at, val))
print('  共 %d 处' % len(found))
