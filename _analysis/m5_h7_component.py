# -*- coding: utf-8 -*-
# M5-H7：0x02795xxx 组件的调用者，以及它自身的反汇编（看它封装了哪些 API）
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
LO, HI = 0x02795200, 0x02795A00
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
print('进入 [%08X,%08X)：%d 条' % (LO, HI, sum(calls.values())))
byto = collections.OrderedDict()
for (fr, to, kind) in sorted(calls):
    byto.setdefault(to, []).append((fr, kind))
for to, srcs in byto.items():
    print('  %08X <- %-3d 处 %s' % (to, len(srcs), ' '.join('%08X(%s)'%(f,k) for f,k in srcs[:8])))
print()
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
print('=== 0x0279532C-0x02795940 反汇编 ===')
cnt = 0
for i in md.disasm(img[0x0279532C-BASE:0x02795940-BASE], 0x0279532C):
    if i.id == 0: continue
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
    cnt += 1
    if cnt > 190: print('  ...'); break
