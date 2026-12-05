# -*- coding: utf-8 -*-
# M5-E1：找 0x024F342C 所在函数的起点、bl 调用者与间接引用
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
def w32(a):
    o = a - BASE; return int.from_bytes(img[o:o+4],'little')
print('=== 从 0x024F342C 往回找 push{...,lr} ===')
start = None
for off in range(0, 0x400, 4):
    a = 0x024F342C - off
    w = w32(a)
    if (w & 0xFFFF0000) == 0xE92D0000 and (w & 0x4000):   # push 含 lr
        start = a; print('  候选 %08X  (0x%08X)' % (a, w)); break
print('  选 %s' % ('%08X' % start if start else '未找到'))
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) != 0xEB000000: continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE + o)
    return out
if start:
    cs = callers(start)
    print('bl -> %08X : %d 处 %s' % (start, len(cs), ' '.join('%08X'%c for c in cs[:12])))
print('=== 镜像里出现 %08X 的字面量（函数指针?）===' % (start or 0))
if start:
    import struct
    pat = struct.pack('<I', start); i = -1; hits = []
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        hits.append(BASE+i)
    print('  %d 处 %s' % (len(hits), ' '.join('%08X'%h for h in hits[:12])))
print('=== 0x024F3200..0x024F3440 反汇编（看函数边界与门禁）===')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for i in md.disasm(img[0x024F3200-BASE:0x024F3440-BASE], 0x024F3200):
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
