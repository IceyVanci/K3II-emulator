# -*- coding: utf-8 -*-
# AL：模式子对象区域 0x40BBDC20..0x40BBDC70（getter 读的是 r0+0x20 = 0x40BBDC40）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
def u16(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 2)), 'little')
    except Exception: return -1
base = 0x40BBDC20
print('对象起始 0x%08X，逐 4 字节：' % base)
for off in range(0, 0x50, 4):
    a = base + off
    v = u32(a)
    tag = ''
    if off + 0x1e == 0x20 + 0x1e - 0x1e: pass
    if a == base + 0x1e: tag = '  <- 0x028342F8 读的 (ldrh +0x1e)'
    if a == base + 0x20: tag = '  <- 0x02834300 读的 (ldrh +0x20)  = “高”'
    if a == base + 0x28: tag = '  <- 0x02834328 读的 (ldrb +0x28)'
    print('   [0x%08X] = 0x%08X%s' % (a, v, tag))
print('')
print('按 16 位看 +0x1c..+0x28：')
for off in range(0x1C, 0x2A, 2):
    print('   +0x%02X (16位) = %d (0x%04X)' % (off, u16(base + off), u16(base + off)))
