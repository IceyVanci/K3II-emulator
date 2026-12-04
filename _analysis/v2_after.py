# -*- coding: utf-8 -*-
# V-2：内核初始化 0x02128194 在启动完 84 个任务之后做什么？谁调用它？
import sys, os, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
def ok_code(a, n=6):
    '粗判：从 a 起连续 n 条能反汇编且不是大量 andeq 这类填充'
    off = a - BASE
    if not (0 <= off < N): return False
    cnt = 0; bad = 0
    for ins in md.disasm(data[off:off+4*n], a):
        cnt += 1
        if ins.mnemonic.startswith('andeq') and ins.op_str in ('r0, r0, r0', 'r0, r0'): bad += 1
    return cnt >= n - 1 and bad <= 1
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
    for ins in md.disasm(data[off:off+(hi-lo)], lo):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str))
    print('')
dump(0x02128280, 0x02128360, '0x02128194 在启动完任务之后（0x021282AC 之后）')
print('== 0x02128194 的调用点（带代码有效性粗判）==')
for c in sorted(callers.get(0x02128194, [])):
    f = encl(c)
    print('   站点 0x%08X  所属 0x%08X  代码有效=%s' % (c, f or -1, ok_code(c - 8)))
print('')
print('== 往上再追一层 ==')
for c in sorted(callers.get(0x02128194, [])):
    f = encl(c)
    if f and ok_code(f):
        for c2 in sorted(callers.get(f, []))[:4]:
            print('   %s 0x%08X 被 0x%08X 调（属于 0x%08X）' % ('', f, c2, encl(c2) or -1))
        dump(f, f + 0x40, '调用者 0x%08X 开头' % f)
        break
