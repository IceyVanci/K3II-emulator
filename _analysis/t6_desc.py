# -*- coding: utf-8 -*-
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
    except Exception: return None
DESC = {2: 0x40B2F900, 3: 0x404A3C84, 6: 0x40B57920, 18: 0x40B5C07C, 65: 0x40BB9098, 66: 0x40BBDA68, 67: 0x40BBDBB8, 73: 0x40C07888}
IMG_LO, IMG_HI = 0x02000000, 0x03010000
for slot, d in sorted(DESC.items()):
    print('== 槽 %2d  r0=0x%08X ==' % (slot, d))
    parts = []
    for k in range(0, 0x30, 4):
        v = u32(d + k)
        parts.append('+%02X=' % k + ('0x%08X' % v if v is not None else '????'))
    print('   ' + ' '.join(parts))
    hits = []
    for k in range(0, 0x100, 4):
        v = u32(d + k)
        if v is not None and IMG_LO <= v < IMG_HI:
            hits.append('+0x%02X=0x%08X' % (k, v))
    print('   指向镜像的字段: ' + (', '.join(hits[:6]) if hits else '无'))
    print('')
