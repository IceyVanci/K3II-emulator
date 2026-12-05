# -*- coding: utf-8 -*-
# AR：整个镜像里，有哪些 setter 会写 [rX,#0x20]（16 位）？重点看 0x0281Cxxx / 0x0283xxxx 家族。
import sys, os, collections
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
import bisect
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None
hits = []
for lo, hi, label in ((0x0281C000, 0x0281C400, '模式对象家族'), (0x02834000, 0x02834600, 'getter 家族')):
    off = lo - BASE
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        if ins.mnemonic in ('strh', 'str') and '#0x20]' in ins.op_str:
            hits.append((label, ins.address, ins.mnemonic, ins.op_str))
print('写 [rX,#0x20] 的指令 %d 条：' % len(hits))
for label, a, m, op in hits:
    cs = sorted(callers.get(a, []))
    print('   %s 0x%08X  %-5s %-16s 被 %d 处调用' % (label, a, m, op, len(cs)))
    for c in cs[:3]:
        print('        站点 0x%08X 属于 0x%08X' % (c, encl(c) or -1))
