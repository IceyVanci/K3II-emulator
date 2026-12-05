# -*- coding: utf-8 -*-
# P1：谁调用“上传层数据”的 0x024F4D14 与“提交/触发”的 0x024F4050？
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
def ok_code(a, n=5):
    off = a - BASE
    if not (0 <= off < N): return False
    cnt = 0; bad = 0
    for ins in md.disasm(data[off:off+4*n], a):
        cnt += 1
        if ins.mnemonic.startswith('andeq') and ins.op_str in ('r0, r0, r0', 'r0, r0'): bad += 1
    return cnt >= n - 1 and bad <= 1
for tgt in (0x024F4D14, 0x024F4050, 0x024F366C, 0x024F41A8):
    cs = sorted(callers.get(tgt, []))
    print('== 0x%08X 的调用点 %d 个 ==' % (tgt, len(cs)))
    for c in cs[:12]:
        f = encl(c)
        print('   站点 0x%08X  属于 0x%08X  该处代码有效=%s' % (c, f or -1, ok_code(c - 8)))
    print('')
