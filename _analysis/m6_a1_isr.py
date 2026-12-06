# -*- coding: utf-8 -*-
# M6-A1：镜像里有没有指向 0x024F3000-0x024F5000 的函数指针（ISR 表 / 初始化表）
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
LO, HI = 0x024F3000, 0x024F5000
hits = []
n = len(img) - 4
for o in range(0, n, 4):
    v = int.from_bytes(img[o:o+4], 'little')
    if LO <= v < HI:
        hits.append((BASE + o, v))
print('镜像里指向 [%08X,%08X) 的字 %d 个' % (LO, HI, len(hits)))
for a, v in hits[:50]:
    print('   %08X -> %08X' % (a, v))
print()
print('=== 另一个方向：谁在读状态块 +0x0C（slot 0x024F3BB0 的用户里找 ldr ...,#0xc]）===')
slots = []
pat = struct.pack('<I', 0x4041E878); i = -1
while True:
    i = img.find(pat, i+1)
    if i < 0: break
    slots.append(BASE + i)
print('  0x4041E878 字面量槽: %s' % ' '.join('%08X'%s for s in slots))
