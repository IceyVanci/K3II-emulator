# -*- coding: utf-8 -*-
# R8：表 B 的等待都汇到 0x0213F4FC。看这一族（0x0213F4xx），找“投递/唤醒”的对应物。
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
def dump(a, n, label):
    print('== %s 0x%08X ==' % (label, a))
    off = a - BASE
    cnt = 0
    for ins in md.disasm(data[off:off + 4 * n], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); cnt += 1
    if cnt == 0: print('   （数据）')
    print('')
dump(0x0213F4FC, 22, '0x0213F4FC')
print('0x0213F000-0x0213F800 内的函数入口与其调用点数：')
for f in [x for x in funcs if 0x0213F000 <= x < 0x0213F800]:
    print('   0x%08X  %d 处调用' % (f, len(callers.get(f, []))))
