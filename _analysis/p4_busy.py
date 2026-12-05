# -*- coding: utf-8 -*-
# P4：谁写 0x4041E880（显示驱动 ctx+8 的 busy/状态字）？
import sys, os, struct, bisect, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
def rd(a): return int.from_bytes(data[a-BASE:a-BASE+4], 'little')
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
def ldr_refs(addr):
    out = []
    for k in range(1, 400):
        a = addr - k * 4
        if a < BASE: break
        w = int.from_bytes(data[a-BASE:a-BASE+4], 'little')
        if (w & 0x0F7F0000) != 0x051F0000: continue
        imm = w & 0xFFF
        tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
        if tgt == addr: out.append(a)
    return out
for T in (0x4041E880, 0x4041E878, 0x4041E888):
    occ = []
    pat = struct.pack('<I', T)
    i = data.find(pat)
    while i != -1:
        occ.append(BASE + i); i = data.find(pat, i + 1)
    refs = []
    for a in occ:
        if a % 4: continue
        for site in ldr_refs(a): refs.append((a, site))
    print('== 0x%08X：字面量 %d 处，被 ldr 引用 %d 处 ==' % (T, len(occ), len(refs)))
    byf = collections.defaultdict(list)
    for pool, site in refs: byf[encl(site)].append(site)
    for f in sorted(byf):
        print('   函数 0x%08X  %d 处: %s' % (f or -1, len(byf[f]), ['0x%08X' % s for s in byf[f][:5]]))
    if not refs: print('   （没有 ldr 引用）')
    print('')
