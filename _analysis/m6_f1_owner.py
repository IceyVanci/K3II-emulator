# -*- coding: utf-8 -*-
# M6-F1：谁持有包装对象 0x40B627D0（找 present 对象的 +0x1C）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
T = [0x40B627D0, 0x40B62830, 0x40B62868, 0x40B2D548]
hits = {v: [] for v in T}
for a in range(0x40000000, 0x41000000, 4):
    try: v = int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: continue
    if v in hits: hits[v].append(a)
for v in T:
    print('  %08X 被 %d 处引用: %s' % (v, len(hits[v]), ' '.join('%08X'%a for a in hits[v][:12])))
print()
print('=== 对每个引用点，打印所在 4 字上下文 ===')
for v in T:
    for a in hits[v][:6]:
        base = a & ~0xF
        vals = [int.from_bytes(bytes(mu.mem_read(base+4*i, 4)), 'little') for i in range(4)]
        print('  %08X (=%08X+%02X): %s' % (a, base, a-base, ' '.join('%08X'%x for x in vals)))
