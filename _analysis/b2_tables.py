# -*- coding: utf-8 -*-
# B2：这些 poster 函数的地址，是不是作为**字面量/表项**出现在镜像里（即被函数指针调用）？
import sys, os, struct, bisect, collections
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
def ldr_refs(addr):
    out = []
    for k in range(1, 900):
        a = addr - k * 4
        if a < BASE: break
        w = int.from_bytes(data[a-BASE:a-BASE+4], 'little')
        if (w & 0x0F7F0000) != 0x051F0000: continue
        imm = w & 0xFFF
        tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
        if tgt == addr: out.append(a)
    return out
TARGETS = [(0x0214CCF0, 'w1 调用者A'), (0x0214CC60, 'w1 调用者B'),
           (0x02150270, 'w3/w5 调用者'), (0x02150398, 'w3 调用者'),
           (0x0214FFB0, 'w4 调用者'), (0x0214FB80, 'w5 调用者A'),
           (0x0214FD10, 'w5 调用者B')]
for t, name in TARGETS:
    pat = struct.pack('<I', t)
    occ = []
    i = data.find(pat)
    while i != -1:
        if i % 4 == 0: occ.append(BASE + i)
        i = data.find(pat, i + 1)
    refs = []
    for a in occ:
        for site in ldr_refs(a): refs.append((a, site))
    print('%-14s 0x%08X：字面量 %d 处，被 ldr 取用 %d 处' % (name, t, len(occ), len(refs)))
    for pool, site in refs[:6]:
        print('     池 0x%08X <- 指令 0x%08X  所在函数 0x%08X' % (pool, site, encl(site) or -1))
    if not refs and occ:
        print('     池地址: %s （可能是表项，用手工方式再查）' % ['0x%08X' % a for a in occ[:6]])
    print('')
