# -*- coding: utf-8 -*-
# M3-J3: is 0x020DAF38 called from the A9 image? and who references its address?
import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
TGT = 0x020DAF38
bls = []
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    t = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if t == TGT: bls.append(site)
print('direct bl callers of 0x%08X: %d %s' % (TGT, len(bls), ['0x%08X' % c for c in bls[:10]]))
pat = struct.pack('<I', TGT)
lits = []
i = data.find(pat)
while i != -1:
    if i % 4 == 0: lits.append(BASE + i)
    i = data.find(pat, i + 1)
print('address used as a literal: %d %s' % (len(lits), ['0x%08X' % a for a in lits[:10]]))
pat2 = struct.pack('<I', TGT | 1)
lits2 = []
i = data.find(pat2)
while i != -1:
    if i % 4 == 0: lits2.append(BASE + i)
    i = data.find(pat2, i + 1)
print('address|1 (thumb) as literal: %d %s' % (len(lits2), ['0x%08X' % a for a in lits2[:10]]))
