# -*- coding: utf-8 -*-
# M3-G2: dump the record table holding handles 105/106/107 and find who references it.
import sys, os, struct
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
print('table region 0x404577E0-0x40457890:')
for a in range(0x404577E0, 0x40457890, 4):
    print('   0x%08X = 0x%08X (%d)' % (a, u32(a) or 0, u32(a) or 0))
print('')
blob = bytes(mu.mem_read(0x40000000, 0xC00000))
def find(val):
    pat = struct.pack('<I', val)
    out = []; i = blob.find(pat)
    while i != -1:
        if i % 4 == 0: out.append(0x40000000 + i)
        i = blob.find(pat, i + 1)
    return out
for probe in (0x40457818, 0x40457800, 0x40457810):
    hits = find(probe)
    print('references to 0x%08X: %d -> %s' % (probe, len(hits), ['0x%08X' % a for a in hits[:8]]))
