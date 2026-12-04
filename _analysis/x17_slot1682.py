# -*- coding: utf-8 -*-
"""X-17：为什么槽16/82 从未被启动？——找批量启动的调用者，并看这两个 TCB 挂在哪条链上。"""
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
def r8(a): return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1
def slot_of(p):
    if TB <= p < TB + NSLOT*ST: return (p - TB)//ST
    return None
print("== 槽16 / 槽82 的 TCB 全貌 ==")
for s in (16, 82, 0, 65, 2):
    t = TB + s*ST
    print("  槽%2d st=0x%02X prio=0x%02X arg=0x%08X" % (s, r8(t+0x3B), r8(t+0x3A), r32(t+0x0C)))
    for off in (0x00, 0x04, 0x68, 0x6C, 0x40, 0x44, 0x48, 0x4C, 0x50, 0x54, 0x58, 0x5C,
                0x70, 0x80, 0xB4, 0xB8, 0xDC, 0xE0):
        v = r32(t+off)
        note = ""
        sl = slot_of(v)
        if sl is not None: note = " -> TCB槽%d" % sl
        elif 0x02000000 <= v < 0x03000000: note = " -> 代码"
        print("      +0x%02X = 0x%08X%s" % (off, v, note))

def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N-4, 4):
    w = int.from_bytes(data[o:o+4], "little")
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
print()
print("== 启动任务 0x02136664 的调用者 ==")
for c in sorted(callers.get(0x02136664, [])):
    print("   站点 0x%08X" % c)
print()
print("== 谁来启动 0x027E0E1C(槽16) / 0x027A9508(槽82) 这两个任务体？==")
print("   （看它们作为 literal 出现在哪）")
import struct
for tgt in (0x027E0E1C, 0x027A9508):
    pat = struct.pack("<I", tgt)
    offs, i = [], data.find(pat)
    while i != -1:
        offs.append(BASE+i); i = data.find(pat, i+1)
    print("   0x%08X 作为字面量出现 %d 处: %s" % (tgt, len(offs), ["0x%08X" % a for a in offs[:8]]))
