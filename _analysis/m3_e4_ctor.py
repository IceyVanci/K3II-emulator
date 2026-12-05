# -*- coding: utf-8 -*-
# M3-E4: find the enclosing function of the object-init code and its callers.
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
print('== 0x0212A530-0x0212A5A0 (object init routine) ==')
off = 0x0212A530 - BASE
for ins in md.disasm(data[off:off + 0x70], 0x0212A530):
    print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
print('')
for probe in (0x0212A544, 0x0212A558, 0x0212A580):
    f = encl(probe)
    cs = sorted(callers.get(f, [])) if f else []
    print('0x%08X -> encl 0x%08X ; callers(%d): %s' % (probe, f or -1, len(cs), ['0x%08X' % c for c in cs[:8]]))
    for c in cs[:6]:
        print('       site 0x%08X in 0x%08X' % (c, encl(c) or -1))
