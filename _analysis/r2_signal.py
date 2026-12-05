# -*- coding: utf-8 -*-
# R2：找表 B 的“置位/信号”函数 —— 在 0x0212C000-0x0212D000（表 B 构造区）里找写 +0x1C 的代码。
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
def scan(lo, hi, label):
    print('== %s 0x%08X-0x%08X 里写 +0x1C 的指令 ==' % (label, lo, hi))
    off = lo - BASE
    found = 0
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        if ins.mnemonic.startswith('str') and '#0x1c' in ins.op_str and 'sp' not in ins.op_str:
            f = encl(ins.address)
            print('   0x%08X  %s %s   所属函数 0x%08X' % (ins.address, ins.mnemonic, ins.op_str, f or -1))
            found += 1
    if not found: print('   （没有）')
    print('')
scan(0x0212C000, 0x0212D000, '表 B 构造区')
scan(0x0212A400, 0x0212B000, '表 A 事件区（对照）')
