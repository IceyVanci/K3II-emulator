# -*- coding: utf-8 -*-
# T1：0x0213F4FC（按优先级入就绪链）只有 4 个调用点 —— 逐个看，找“不做掩码匹配”的那个。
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
TARGET = 0x0213F4FC
cs = sorted(callers.get(TARGET, []))
print('0x%08X 的 %d 个调用点：' % (TARGET, len(cs)))
for c in cs:
    print('   站点 0x%08X  属于函数 0x%08X' % (c, encl(c) or -1))
print('')
def dump(lo, n, label):
    print('== %s 0x%08X ==' % (label, lo))
    off = lo - BASE
    cnt = 0
    for ins in md.disasm(data[off:off + 4 * n], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); cnt += 1
    if cnt == 0: print('   （数据）')
    print('')
for c in cs:
    f = encl(c)
    if f:
        dump(f, 26, '调用者 0x%08X（站点 0x%08X）' % (f, c))
