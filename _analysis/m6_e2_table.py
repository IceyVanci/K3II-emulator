# -*- coding: utf-8 -*-
# M6-E2：RAM 里谁持有 0x02752FA4 / 0x02752074（函数表 / 虚表）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
TARGETS = {0x02752FA4: 'present 入口', 0x02752074: 'present 主体', 0x02795764: 'commit 包装'}
REGIONS = [(0x40000000, 0x41000000), (0x80000000, 0x81000000), (0x70000000, 0x70400000)]
hits = {k: [] for k in TARGETS}
for lo, hi in REGIONS:
    for a in range(lo, hi, 4):
        try:
            v = int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
        except Exception:
            continue
        if v in TARGETS:
            hits[v].append(a)
for v, name in TARGETS.items():
    print('  %08X (%s)：%d 处 %s' % (v, name, len(hits[v]), ' '.join('%08X'%a for a in hits[v][:10])))
if not any(hits.values()):
    print('  三个地址在 RAM 里都没有被当作指针存放')
