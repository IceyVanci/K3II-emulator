# -*- coding: utf-8 -*-
"""R-1：把 0xFFFB0000 的**真实**引用点找出来（只认「ldr rX,[pc,#imm] 指向它」），
   然后列出每个引用点的函数与用途。顺带对 0xCB000000 / 0x30030000 做同样处理。
"""
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
bl_callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], "little")
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: bl_callers[tgt].add(site)
funcs = sorted(bl_callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None

def ldr_targets(addr):
    """谁把 addr 当字面量读？返回 [(ldr_site, rd)]。"""
    out = []
    for k in range(1, 600):
        a = addr - k * 4
        if a < BASE: break
        w = int.from_bytes(data[a-BASE:a-BASE+4], "little")
        if (w & 0x0F7F0000) != 0x051F0000:     # ldr rD,[pc,#imm]（U 位可 0/1）
            continue
        imm = w & 0xFFF
        tgt = a + 8 + (imm if (w >> 23) & 1 else -imm)
        if tgt == addr:
            out.append((a, (w >> 12) & 0xF))
    return out

TARGETS = [0xFFFB0000, 0xFFFB0008, 0xFFFB000C, 0xFFFB0010,
           0xCB000000, 0x30030000, 0x30020000]
for t in TARGETS:
    import struct
    pat = struct.pack("<I", t)
    occ, i = [], data.find(pat)
    while i != -1:
        occ.append(BASE + i); i = data.find(pat, i + 1)
    refs = []
    for a in occ:
        if a % 4: continue
        for site, rd in ldr_targets(a):
            refs.append((a, site, rd))
    print("== 0x%08X：字面量 %d 处，被 ldr 引用 %d 处 ==" % (t, len(occ), len(refs)))
    byf = collections.defaultdict(list)
    for pool, site, rd in refs:
        byf[encl(site)].append((pool, site, rd))
    for f in sorted(byf):
        print("   函数 0x%08X  %d 处: %s" % (f, len(byf[f]),
              ["池0x%08X@0x%08X(r%d)" % x for x in byf[f][:6]]))
    if not refs: print("   （没有 ldr 引用）")
    print()
