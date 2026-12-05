# -*- coding: utf-8 -*-
# M3-H6: inspect 0x40484700-0x40484780 (candidate display object table) and its referrers.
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
print('region 0x40484700-0x40484780:')
for a in range(0x40484700, 0x40484780, 4):
    v = u32(a)
    print('   0x%08X = 0x%08X' % (a, v if v is not None else 0))
print('')
DRAM_LO, DRAM_HI = 0x40000000, 0x40C00000
blob = bytes(mu.mem_read(DRAM_LO, DRAM_HI - DRAM_LO))
def find(val):
    pat = struct.pack('<I', val)
    out = []; i = blob.find(pat)
    while i != -1:
        if i % 4 == 0: out.append(DRAM_LO + i)
        i = blob.find(pat, i + 1)
    return out
for probe in (0x40484700, 0x40484704, 0x40484734, 0x40484710):
    print('refs to 0x%08X: %s' % (probe, ['0x%08X' % a for a in find(probe)[:8]]))
print('')
print('image literals pointing into 0x404847xx:')
DATA = img
n = 0
for o in range(0, len(DATA) - 4, 4):
    v = int.from_bytes(DATA[o:o+4], 'little')
    if 0x40484600 <= v < 0x40484900:
        print('   0x%08X = 0x%08X' % (0x02000000 + o, v))
        n += 1
        if n > 10: break
if n == 0: print('   (none)')
