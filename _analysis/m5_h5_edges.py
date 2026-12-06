# -*- coding: utf-8 -*-
# M5-H5：谁进入 0x024F3000-0x024F5000 这段驱动（bl 与 b 都算）
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
LO, HI = 0x024F3000, 0x024F5000
calls = collections.Counter()   # (from, to)
n = len(img) - 4
for o in range(0, n, 4):
    w = int.from_bytes(img[o:o+4],'little')
    op = w & 0xFF000000
    if op not in (0xEB000000, 0xEA000000):   # bl / b
        continue
    imm = w & 0xFFFFFF
    if imm & 0x800000: imm -= 0x1000000
    tgt = ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF
    if LO <= tgt < HI:
        calls[(BASE + o, tgt, 'bl' if op == 0xEB000000 else 'b')] += 1
print('进入 [%08X,%08X) 的调用/跳转共 %d 条' % (LO, HI, sum(calls.values())))
byto = collections.Counter()
for (fr, to, kind), c in calls.items(): byto[to] += c
print('被进入的函数数 = %d' % len(byto))
for to, c in sorted(byto.items()):
    srcs = [fr for (fr, t, k) in calls if t == to]
    print('  -> %08X  来自 %-3d 处: %s' % (to, len(srcs), ' '.join('%08X'%s for s in srcs[:6])))
print()
print('=== 关键目标单独看 ===')
for key in (0x024F3100, 0x024F320C, 0x024F4ABC, 0x024F41A8, 0x024F4D14):
    srcs = [(fr, k) for (fr, t, k) in calls if t == key]
    print('  %08X <- %d 处 %s' % (key, len(srcs), ' '.join('%08X(%s)'%(f,k) for f,k in srcs[:8])))
