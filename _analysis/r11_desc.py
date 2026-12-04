# -*- coding: utf-8 -*-
"""R-11：谁引用 0x02036B28 那张 DSP 下载描述符？"""
import sys, os, struct, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], "little")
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
        w = int.from_bytes(data[a-BASE:a-BASE+4], "little")
        if (w & 0x0F7F0000) != 0x051F0000: continue
        imm = w & 0xFFF
        tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
        if tgt == addr: out.append((a, (w >> 12) & 0xF))
    return out
for t in (0x02036B28, 0x02036B2C, 0x02036B30, 0x02036B34, 0x02036B38, 0x02036B3C, 0x02036B40):
    pat = struct.pack("<I", t)
    occ, i = [], data.find(pat)
    while i != -1:
        occ.append(BASE + i); i = data.find(pat, i+1)
    refs = []
    for a in occ:
        if a % 4: continue
        for site, rd in ldr_refs(a):
            refs.append((a, site, rd))
    print("0x%08X  字面量 %d 处  ldr 引用 %d 处" % (t, len(occ), len(refs)))
    for pool, site, rd in refs[:6]:
        print("     池 0x%08X <- 指令 0x%08X(r%d)  函数 0x%08X" % (pool, site, rd, encl(site) or -1))
