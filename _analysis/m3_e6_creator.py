# -*- coding: utf-8 -*-
# M3-E6: identify the creator at 0x02143780 (caller of the object-service fn-A).
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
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
print('== around 0x02143780 ==')
off = 0x02143740 - BASE
for ins in md.disasm(data[off:off + 0x60], 0x02143740):
    mk = '   <<< call site' if ins.address == 0x02143780 else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
print('')
f = encl(0x02143780)
print('enclosing function = 0x%08X' % (f or -1))
if f:
    cs = sorted(callers.get(f, []))
    print('callers of 0x%08X (%d): %s' % (f, len(cs), ['0x%08X' % c for c in cs[:8]]))
    off2 = f - BASE
    print('')
    print('== function head 0x%08X ==' % f)
    for ins in md.disasm(data[off2:off2 + 0x40], f):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
