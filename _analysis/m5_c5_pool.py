# -*- coding: utf-8 -*-
# M5-C5：常量池解码 + pump 结构 +0x50..0x7F 的实际值
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
def lit(a):
    o = a - BASE; return int.from_bytes(img[o:o+4],'little')
print('=== 常量池 0x024F3B80..0x024F3C20 ===')
for a in range(0x024F3B80, 0x024F3C20, 4):
    print('  %08X = %08X' % (a, lit(a)))
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
R5 = 0x4041E878
print('=== pump 结构 0x4041E878 +0x50..0x9F（检查点态）===')
for off in range(0x50, 0xA0, 4):
    v = int.from_bytes(bytes(mu.mem_read(R5+off,4)),'little')
    print('  +%02X = %08X' % (off, v))
print('=== 同样区域 0x4041E8C8..0x4041E8D8 (capacity/fp) ===')
print('  溢出检查：见上一段')
print('  溢出检查：见上一段')
print('  溢出检查：见上一段')
print('  溢出检查：见上一段')
cur = getattr(cpu, 'ins', 0)
print('ins=%d' % cur)
