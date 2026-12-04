
# -*- coding: utf-8 -*-
"""gpio_sites.py - 反查：所有被代码"物化"出来的外设绝对地址 + 物化点

物化 = pc 相对 LDR 字面量 / movw+movt 立即数构造 / adr
只读镜像。
"""
import sys, struct, collections, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

IMG = "_analysis/p0_image.bin"
BASE = 0x02000000
data = open(IMG, "rb").read()
N = len(data)
words = np.frombuffer(data, dtype="<u4")
half  = np.frombuffer(data, dtype="<u2")

def OFF(a): return a - BASE

# ---------- ARM LDR(pc) ----------
lit = collections.defaultdict(list)   # target -> [(site, mode, kind)]
is_ldr = ((words & np.uint32(0x0F1F0000)) == np.uint32(0x051F0000))
for i in np.nonzero(is_ldr)[0]:
    i = int(i); w = int(words[i]); site = BASE + i * 4
    imm = w & 0xFFF
    tgt = site + 8 + (imm if (w >> 23) & 1 else -imm)
    lit[tgt].append((site, "ARM", "LDRB" if (w >> 22) & 1 else "LDR"))
# ---------- Thumb ----------
for i in np.nonzero((half & np.uint16(0xF800)) == np.uint16(0x4800))[0]:
    i = int(i); site = BASE + i * 2
    lit[((site + 4) & ~3) + (int(half[i]) & 0xFF) * 4].append((site, "THUMB", "T16-LDR"))
for pair, nm in ((0xF8DF, "T32-LDR"), (0xF89F, "T32-LDRB")):
    for i in np.nonzero(half == np.uint16(pair))[0]:
        i = int(i)
        if i + 1 >= len(half): continue
        site = BASE + i * 2
        lit[((site + 4) & ~3) + (int(half[i+1]) & 0xFFF)].append((site, "THUMB", nm))

# ---------- movw / movt (ARM + Thumb32) ----------
# ARM movw: cond 0011 0000 imm4 Rd imm12 -> (w & 0x0FF00000)==0x03000000
# ARM movt: cond 0011 0100 ...             -> ==0x03400000
mw, mt = {}, {}
for i in np.nonzero((words & np.uint32(0x0FF00000)) == np.uint32(0x03000000))[0]:
    i = int(i); w = int(words[i]); rd = (w >> 12) & 0xF
    imm = ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
    mw.setdefault(rd, []).append((BASE + i*4, imm))
for i in np.nonzero((words & np.uint32(0x0FF00000)) == np.uint32(0x03400000))[0]:
    i = int(i); w = int(words[i]); rd = (w >> 12) & 0xF
    imm = ((w >> 16) & 0xF) << 12 | (w & 0xFFF)
    mt.setdefault(rd, []).append((BASE + i*4, imm))
mv = collections.defaultdict(list)
for rd, lst in mw.items():
    for (sa, lo) in lst:
        for (sb, hi) in mt.get(rd, []):
            if 0 < sb - sa <= 0x40 and (sb - sa) % 4 == 0:
                mv[(hi << 16) | lo].append((sa, sb))
# Thumb32 movw: 1111 0i10 0100 imm4 | 0 imm3 Rd imm8  (i=bit26)
h2 = half.astype(np.uint32)
for i in range(0, len(half) - 1, 2):
    hw1 = int(half[i]); hw2 = int(half[i+1])
    # movw T3: 11110 i 10 0100 imm4 | 0 imm3 Rd imm8
    if (hw1 & 0xFBF0) == 0xF240:
        imm4 = hw1 & 0xF; i_bit = (hw1 >> 10) & 1
        imm3 = (hw2 >> 12) & 0x7; rd = (hw2 >> 8) & 0xF; imm8 = hw2 & 0xFF
        imm = (imm4 << 12) | (i_bit << 11) | (imm3 << 8) | imm8
        mw.setdefault(("T", rd), []).append((BASE + i*2, imm))
    elif (hw1 & 0xFBF0) == 0xF2C0:  # movt T1
        imm4 = hw1 & 0xF; i_bit = (hw1 >> 10) & 1
        imm3 = (hw2 >> 12) & 0x7; rd = (hw2 >> 8) & 0xF; imm8 = hw2 & 0xFF
        imm = (imm4 << 12) | (i_bit << 11) | (imm3 << 8) | imm8
        mt.setdefault(("T", rd), []).append((BASE + i*2, imm))
for rd, lst in mw.items():
    if not (isinstance(rd, tuple)): continue
    for (sa, lo) in lst:
        for (sb, hi) in mt.get(rd, []):
            if 0 < sb - sa <= 0x40:
                mv[(hi << 16) | lo].append((sa, sb))

print("[sites] LDR-物化目标 %d 个; movw/movt 目标 %d 个" % (len(lit), len(mv)))

RANGES = {
 "0x2000_0000..0x2087_FFFF (A9片上)": (0x20000000, 0x2087FFFF),
 "0x20A0_0000..0x20CF_FFFF (A9片上2)": (0x20A00000, 0x20CFFFFF),
 "0x3000_0000..0x3003_FFFF (目标区)": (0x30000000, 0x3003FFFF),
 "0x3001_0000..0x3001_4FFF": (0x30010000, 0x30014FFF),
 "0x3001_0000..0x3001_0FFF (目标页)": (0x30010000, 0x30010FFF),
 "0xD000_0000..0xDFFF_FFFF": (0xD0000000, 0xDFFFFFFF),
 "0xF000_0000..0xFFFF_FFFF": (0xF0000000, 0xFFFFFFFF),
 "0xFFF0_0000..0xFFFF_FFFF (EXIU?)": (0xFFF00000, 0xFFFFFFFF),
}
def in_any(a):
    return any(lo <= a <= hi for lo, hi in RANGES.values())

for name, (lo, hi) in RANGES.items():
    ts = sorted([a for a in lit if lo <= a <= hi])
    vm = sorted([a for a in mv  if lo <= a <= hi])
    print("\n===== %s : LDR 物化目标 %d 个, movw/movt 目标 %d 个" % (name, len(ts), len(vm)))
    pages = collections.Counter(a & 0xFFFFF000 for a in ts)
    if ts:
        print("  页分布(前12): " + "  ".join("0x%08X x%d" % (p, c) for p, c in pages.most_common(12)))
    for a in ts[:200]:
        ss = sorted(lit[a])
        print("   0x%08X  LDR站 %-3d  首站 %s" % (a, len(ss),
              "  ".join("%s:%s@0x%08X" % (m[:4], k, s) for (s, m, k) in ss[:4])))
    if vm:
        for a in vm[:60]:
            print("   [movw/movt] 0x%08X 站 %s" % (a, " ".join("0x%08X+0x%08X" % x for x in sorted(mv[a])[:4])))

# ---------- 0x30010434 专项 ----------
print("\n===== 0x30010434 专项 =====")
T = 0x30010434
print(" LDR 物化点: %s" % (lit.get(T) or "无"))
print(" movw/movt: %s" % (mv.get(T) or "无"))
raw = [BASE + int(i)*4 for i in np.nonzero(words == np.uint32(T))[0]]
print(" 字面量出现 %d 次 @ %s" % (len(raw), " ".join("0x%08X" % a for a in raw)))
for a in raw:
    off = OFF(a)
    lo = max(0, off - 0x40); hi = min(N, off + 0x40)
    chunk = data[lo:hi]
    print("\n --- 出现点 0x%08X, 前 0x40/后 0x40 字节（地址列）---" % a)
    for k in range(0, len(chunk), 4):
        a2 = BASE + lo + k
        print("   0x%08X: %08X%s" % (a2, int.from_bytes(chunk[k:k+4], "little"),
              "   <== 0x30010434" if a2 == a else ""))
