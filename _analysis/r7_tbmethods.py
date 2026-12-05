# -*- coding: utf-8 -*-
# R7：表 B 的派发描述符给的方法 0x0212C81C / 0x0212C82C（表 A 对应 0x0212A410 / 0x0212A420）。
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
dump(0x0212C81C, 8, '表B 方法 0x0212C81C')
dump(0x0212C82C, 8, '表B 方法 0x0212C82C')
dump(0x0212A410, 8, '表A 对应 0x0212A410')
dump(0x0212A420, 8, '表A 对应 0x0212A420')
print('调用者统计：')
for a in (0x0212C81C, 0x0212C82C, 0x0212A410, 0x0212A420):
    cs = sorted(callers.get(a, []))
    print('   0x%08X : %d 个 bl 调用点 %s' % (a, len(cs), ['0x%08X' % c for c in cs[:5]]))
