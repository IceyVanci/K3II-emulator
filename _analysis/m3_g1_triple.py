# -*- coding: utf-8 -*-
# M3-G1: find a structure holding the handle triple (105,106,107) consecutively.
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
def u32(a):
    off = a - DRAM_LO
    if 0 <= off <= len(blob) - 4:
        return int.from_bytes(blob[off:off+4], 'little')
    return None
print('search for consecutive (105,106,107):')
pat = struct.pack('<III', 105, 106, 107)
i = blob.find(pat)
n = 0
while i != -1 and n < 10:
    if i % 4 == 0:
        a = DRAM_LO + i
        print('   found at 0x%08X   +-8: %s' % (a, [u32(a + d) for d in (-8, -4, 0, 4, 8, 12)]))
        n += 1
    i = blob.find(pat, i + 1)
if n == 0:
    print('   (none)')
print('')
print('search for any single 105 with 106 nearby:')
pat2 = struct.pack('<I', 105)
i = blob.find(pat2)
cnt = 0
while i != -1 and cnt < 40:
    if i % 4 == 0:
        a = DRAM_LO + i
        near = [u32(a + d) for d in (4, 8, 12, 16, -4)]
        if 106 in near or 107 in near:
            print('   0x%08X  self=105 near=%s' % (a, [v for v in near]))
            cnt += 1
    i = blob.find(pat2, i + 1)
print('   candidates: %d' % cnt)
