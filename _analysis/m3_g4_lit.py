# -*- coding: utf-8 -*-
# M3-G4: which instruction loads the literal 0x40457328, and what function is it in?
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
def ldr_refs(pool):
    out = []
    for k in range(1, 1000):
        a = pool - k * 4
        if a < BASE: break
        w = int.from_bytes(data[a-BASE:a-BASE+4], 'little')
        if (w & 0x0F7F0000) != 0x051F0000: continue
        imm = w & 0xFFF
        tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
        if tgt == pool: out.append((a, (w >> 12) & 0xF))
    return out
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], 'little')
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
pool = 0x027072D8
refs = ldr_refs(pool)
print('instructions loading pool 0x%08X: %s' % (pool, [('0x%08X' % a, 'r%d' % rd) for a, rd in refs]))
for a, rd in refs[:4]:
    lo = a - 0x30
    off = lo - BASE
    print('')
    print('== context around 0x%08X ==' % a)
    for ins in md.disasm(data[off:off + 0x40], lo):
        mk = '   <<< loads the table literal' if ins.address == a else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
