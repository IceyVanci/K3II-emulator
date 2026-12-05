# -*- coding: utf-8 -*-
# M3-E1: who holds pointers to the display tasks' wait objects (handles 105/106/107)?
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
TA, SA = 0x40A01808, 0x20
TB, ST = 0x409F8008, 0xF0
DRAM_LO, DRAM_HI = 0x40000000, 0x40C00000
blob = bytes(mu.mem_read(DRAM_LO, DRAM_HI - DRAM_LO))
def u32(a):
    return int.from_bytes(blob[a - DRAM_LO:a - DRAM_LO + 4], 'little')
def slot_of(a):
    if TB <= a < TB + 96 * ST:
        return (a - TB) // ST
    return None
def find(val):
    pat = struct.pack('<I', val)
    out = []
    i = blob.find(pat)
    while i != -1:
        if i % 4 == 0: out.append(DRAM_LO + i)
        i = blob.find(pat, i + 1)
    return out
for h in (105, 106, 107):
    obj = TA + (h - 1) * SA
    hits = find(obj)
    print('handle %d -> object 0x%08X : %d 处引用' % (h, obj, len(hits)))
    for a in hits[:10]:
        s = slot_of(a)
        tag = ('  TCB of slot %d (+0x%02X)' % (s, a - (TB + s * ST))) if s is not None else ''
        print('    0x%08X%s' % (a, tag))
    print('')
