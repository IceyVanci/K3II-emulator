# -*- coding: utf-8 -*-
"""X-22：谁引用了这些「持有句柄的槽」？—— 找代码里出现的这些地址字面量。"""
import sys, os, struct, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
TARGETS = [0x40457800, 0x4045780C, 0x40457818, 0x40457824, 0x40457830,
           0x4040B49C, 0x4040B630, 0x404A2CAC, 0x404A2CB4, 0x404A2CBC, 0x404A2CC4,
           0x40457804, 0x40457810, 0x4045781C, 0x40457828, 0x40457834]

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

for t in TARGETS:
    pat = struct.pack("<I", t)
    offs, i = [], data.find(pat)
    while i != -1:
        offs.append(BASE + i); i = data.find(pat, i + 1)
    print("0x%08X 作为字面量 %d 处" % (t, len(offs)))
    for a in offs[:8]:
        e = encl(a)
        print("    池 0x%08X  所在函数 0x%08X" % (a, e if e else -1))
print()
print("== 0x40457800 附近 0x60 字节的内容（看表结构）==")
from k3ii.engine import snapshot as S
root = os.path.dirname(here)
cpu, _ = S.restore(data, S.read(os.path.join(root, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
mu = cpu.mu
for base in (0x404577E0, 0x4040B480, 0x404A2C90):
    print("  @0x%08X:" % base)
    for row in range(0, 6):
        vals = []
        for col in range(0, 4):
            a = base + row*16 + col*4
            try: vals.append("%08X" % int.from_bytes(bytes(mu.mem_read(a, 4)), "little"))
            except Exception: vals.append("--------")
        print("     0x%08X: %s" % (base + row*16, " ".join(vals)))
