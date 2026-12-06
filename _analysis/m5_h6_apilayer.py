# -*- coding: utf-8 -*-
# M5-H6：谁调用显示 API 层 0x024B6F00-0x024B7400
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
LO, HI = 0x024B6F00, 0x024B7400
calls = collections.Counter()
n = len(img) - 4
for o in range(0, n, 4):
    w = int.from_bytes(img[o:o+4],'little')
    op = w & 0xFF000000
    if op not in (0xEB000000, 0xEA000000):
        continue
    imm = w & 0xFFFFFF
    if imm & 0x800000: imm -= 0x1000000
    tgt = ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF
    if LO <= tgt < HI:
        calls[(BASE + o, tgt, 'bl' if op == 0xEB000000 else 'b')] += 1
print('进入 API 层 [%08X,%08X) 的调用共 %d 条，%d 个入口' % (LO, HI, sum(calls.values()), len(set(t for (_,t,_) in calls))))
byto = collections.OrderedDict()
for (fr, to, kind) in sorted(calls):
    byto.setdefault(to, []).append((fr, kind))
for to, srcs in byto.items():
    print('  %08X <- %-3d 处 %s' % (to, len(srcs), ' '.join('%08X(%s)'%(f,k) for f,k in srcs[:8])))
print()
print('=== 那些调用点落在哪个函数里（往回找最近的 push{...,lr}）===')
def enclosing(a):
    for off in range(0, 0x1200, 4):
        p = a - off
        if p < BASE: break
        w = int.from_bytes(img[p-BASE:p-BASE+4],'little')
        if (w & 0xFFFF0000) == 0xE92D0000:
            return p
    return None
seen = set()
for (fr, to, kind) in sorted(calls):
    f = enclosing(fr)
    key = (f, to)
    if key in seen: continue
    seen.add(key)
    print('  %08X 调用 %08X (%s)  所在函数起 %s' % (fr, to, kind, ('%08X'%f) if f else '?'))
