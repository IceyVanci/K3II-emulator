# -*- coding: utf-8 -*-
# M5-C1：内嵌 C-Core 子程序里是否引用显示驱动的结构/寄存器
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
BLO = 0x020DAC60; BHI = 0x020E84E8
blob = img[BLO-BASE:BHI-BASE]
print('blob 长度 = 0x%X (%d)' % (len(blob), len(blob)))
TARGETS = [('pump struct', 0x4041E878), ('layer table', 0x404A7900),
           ('dpu layer0 regs', 0x20800620), ('dpu base', 0x20800000),
           ('dpu strobe', 0x20800618), ('dpu ctl420', 0x20800420),
           ('dpu trig', 0x20800500), ('dpu commit', 0x2080001C),
           ('task tbl', 0x40484708)]
for name, v in TARGETS:
    pat = struct.pack('<I', v)
    inb = []; i = -1
    while True:
        i = blob.find(pat, i+1)
        if i < 0: break
        inb.append(BLO+i)
    ini = []; i = -1
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        ini.append(BASE+i)
    print('%-16s %08X : blob 内 %d 处 %s | 全镜像 %d 处' %
          (name, v, len(inb), ' '.join('%08X'%a for a in inb[:6]), len(ini)))
print('--- blob 内所有 0x208xxxxx 形态的字面量 ---')
seen = {}
for o in range(0, len(blob)-4, 4):
    v = int.from_bytes(blob[o:o+4],'little')
    if 0x20800000 <= v < 0x20830000:
        seen.setdefault(v, []).append(BLO+o)
for v in sorted(seen):
    print('   %08X x%d  @ %s' % (v, len(seen[v]), ' '.join('%08X'%a for a in seen[v][:4])))
