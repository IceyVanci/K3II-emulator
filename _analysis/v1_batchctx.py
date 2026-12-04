# -*- coding: utf-8 -*-
# V-1：批量启动那 84 个任务的两个调用点（0x02136FD8 / 0x021370AC）在什么函数里？
#      那个函数在启动完之后又做了什么？—— 这最可能是“启动收尾”的第一枪。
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
def dump(lo, hi, label):
    print('=' * 72); print(label); print('=' * 72)
    off = lo - BASE
    n = 0
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        mark = '   <<<' if ins.address in (0x02136FD8, 0x021370AC) else ''
        print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mark)); n += 1
    if n == 0: print('   （数据）')
    print('')
for site in (0x02136FD8, 0x021370AC):
    f = encl(site)
    print('调用点 0x%08X 属于函数 0x%08X；该函数被 %d 处调用' % (site, f or -1, len(callers.get(f, []))))
    for c in sorted(callers.get(f, []))[:5]:
        print('   被 0x%08X 调用（属于 0x%08X）' % (c, encl(c) or -1))
    print('')
f = encl(0x021370AC)
dump(f, min(f + 0x180, 0x0300F000), '启动函数 0x%08X 全文（前 0x180 字节）' % f)
