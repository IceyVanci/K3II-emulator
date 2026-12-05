# -*- coding: utf-8 -*-
# Q2：工人用 0x02718B60(queue, &item, timeout) 阻塞取工作项。找它的同族（取/放）。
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
print('== 0x02718B60 的调用者 %d 个 ==' % len(callers.get(0x02718B60, [])))
for c in sorted(callers.get(0x02718B60, []))[:8]:
    print('   站点 0x%08X 属于 0x%08X' % (c, encl(c) or -1))
print('')
def dump(lo, n, label):
    print('=' * 70); print('%s 0x%08X' % (label, lo)); print('=' * 70)
    off = lo - BASE
    for ins in md.disasm(data[off:off + 4 * n], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x02718B60, 30, '取工作项 0x02718B60')
