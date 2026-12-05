# -*- coding: utf-8 -*-
# S2-B：在 DRAM 里找这个类的**所有实例**（以 vptr 0x02A68A78 / 0x02A68AB4 为标记），
#       比较它们的 +0x18 / +0x2C，看有没有被 arm 过的实例。
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
DRAM_LO, DRAM_HI = 0x40000000, 0x40C00000
blob = bytes(mu.mem_read(DRAM_LO, DRAM_HI - DRAM_LO))
print('DRAM 读取 %d 字节' % len(blob))
def find(val):
    pat = struct.pack('<I', val)
    out = []
    i = blob.find(pat)
    while i != -1:
        if i % 4 == 0: out.append(DRAM_LO + i)
        i = blob.find(pat, i + 1)
    return out
def u32(a): return int.from_bytes(blob[a - DRAM_LO:a - DRAM_LO + 4], 'little')
for vt, label in ((0x02A68A78, 'vptr A'), (0x02A68AB4, 'vptr B')):
    hits = find(vt)
    print('')
    print('== vptr %s 0x%08X：DRAM 里 %d 处 ==' % (label, vt, len(hits)))
    for a in hits[:12]:
        if label == 'vptr A':
            base = a
        else:
            base = a - 8
        try:
            f18 = u32(base + 0x18); f1c = u32(base + 0x1C); f20 = u32(base + 0x20)
            flag = blob[base + 0x2C - DRAM_LO]
        except Exception:
            continue
        print('   对象 0x%08X  +0x18=0x%08X  +0x1C=0x%08X  +0x20=0x%08X  +0x2C=%d%s'
              % (base, f18, f1c, f20, flag,
                 '   <<< 被 arm 过！' if (f18 or flag) else ''))
