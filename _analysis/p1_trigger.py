# -*- coding: utf-8 -*-
# P1：0x024F409C 是槽 66 唤醒后反复写 DPU 触发位的 PC。看它所在的函数到底在等什么。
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
f = encl(0x024F409C)
print('0x024F409C 所属函数 = 0x%08X' % (f or -1))
lo = f if f else 0x024F4000
lo = max(lo, 0x024F4000)
print('')
print('== 0x%08X 起 100 条 ==' % lo)
off = lo - BASE
n = 0
for ins in md.disasm(data[off:off+4*100], lo):
    mark = '   <<< 触发位写' if ins.address == 0x024F409C else ''
    print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mark))
    n += 1
