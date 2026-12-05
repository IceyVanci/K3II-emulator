# -*- coding: utf-8 -*-
# M5-B3：静态找所有引用 0x4041E878（pump 结构）与 0x404A7900（层表）的字面量槽
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def slots(v):
    pat = struct.pack('<I', v); i = -1; out = []
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        if (i - (BASE & 0)) % 4 == 0: out.append(BASE + i)
    return out
def enclosing(a):
    '向回找最近的 push{...,lr}（0xE92D4xxx）作为函数起点候选；找不到就退到 4 字节对齐的 bx 之后'
    for off in range(0, 0x2000, 4):
        p = a - off
        w = int.from_bytes(img[p-BASE:p-BASE+4],'little')
        if (w & 0xFFFF0000) == 0xE92D0000:
            return p
    return None
for name, v in (('pump struct', 0x4041E878), ('layer table', 0x404A7900),
                ('dpu layer regs', 0x20800620), ('dpu 0x420', 0x20800420)):
    ss = slots(v)
    print('=== %s %08X：%d 个字面量槽 ===' % (name, v, len(ss)))
    seen = []
    for s in ss:
        f = enclosing(s)
        if f is not None and f not in seen:
            seen.append(f)
        print('   slot %08X  所在函数起 %s' % (s, '%08X' % f if f else '?'))
    print('   函数去重：%s' % ' '.join('%08X' % f for f in seen))
