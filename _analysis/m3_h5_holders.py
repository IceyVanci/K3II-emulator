# -*- coding: utf-8 -*-
# M3-H5: handles live in each task's context object at +0x28. Who holds those context objects?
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
    if 0 <= off <= len(blob) - 4: return int.from_bytes(blob[off:off+4], 'little')
    return None
TB, ST = 0x409F8008, 0xF0
def slot_of(a):
    if TB <= a < TB + 96 * ST: return (a - TB) // ST
    return None
def find(val):
    pat = struct.pack('<I', val)
    out = []; i = blob.find(pat)
    while i != -1:
        if i % 4 == 0: out.append(DRAM_LO + i)
        i = blob.find(pat, i + 1)
    return out
for tag, base in (('slot65 obj', 0x40BB90A0), ('slot66 obj', 0x40BBDA60), ('slot67 obj', 0x40BBDBB0)):
    hits = find(base)
    print('%s 0x%08X: %d refs' % (tag, base, len(hits)))
    for a in hits[:10]:
        s = slot_of(a)
        extra = ('  TCB slot %d +0x%02X' % (s, a - (TB + s * ST))) if s is not None else ''
        print('   0x%08X%s' % (a, extra))
    print('')
print('verify +0x28 of each object:')
for base in (0x40BB90A0, 0x40BBDA60, 0x40BBDBB0):
    print('   0x%08X +0x28 = %s' % (base, u32(base + 0x28)))
