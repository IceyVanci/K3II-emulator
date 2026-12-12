# -*- coding: utf-8 -*-
"""R04 part1"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
ART_LO, ART_HI = 0x029E0000, 0x02A00000
UI_LO, UI_HI = 0x02E38000, 0x02E51000
GLYPH_BLIT = 0x0282A940
DRAW_STRING = 0x0282AC54

data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from


def word(a):
    o = a - BASE
    if o < 0 or o + 4 > len(data):
        return None
    return W(data, o)[0]

def is_push_lr(w):
    return w is not None and (w & 0xFFFF4000) == 0xE92D4000


def is_push_any(w):
    return w is not None and (w & 0xFFFF0000) == 0xE92D0000


def is_pop_pc(w):
    return w is not None and (w & 0xFFFF8000) == 0xE8BD8000


def is_bx_lr(w):
    return w == 0xE12FFF1E


def func_start(a, back=0x2000):
    x = a - 4
    lo = max(BASE, a - back)
    while x >= lo:
        w = word(x)
        if is_push_lr(w):
            return x
        if is_pop_pc(w) or is_bx_lr(w):
            return x + 4
        x -= 4
    return None


def code_refs():
    refs = []
    n = len(data) // 4
    for i in range(n):
        w = W(data, i * 4)[0]
        a = BASE + i * 4
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            u = (w >> 23) & 1
            tgt = a + 8 + (imm if u else -imm)
            refs.append((a, tgt, "ldr"))
            continue
        if (w & 0x0FFF0000) == 0x028F0000:
            refs.append((a, a + 8 + (w & 0xFFF), "adr+"))
            continue
        if (w & 0x0FFF0000) == 0x024F0000:
            refs.append((a, a + 8 - (w & 0xFFF), "adr-"))
            continue
    return refs

def part_a_and_b():
    refs = code_refs()
    print("代码取址指令 LDR/ADR: %d 条" % len(refs))
    inimg = [(a, t, k) for (a, t, k) in refs if BASE <= t < END]
    print("目标落在镜像内: %d 条; 不重复目标: %d 个" % (len(inimg), len(set(t for _, t, _ in inimg))))

    print("")
    print("=== A. 目标地址按 64KB 汇总 (按不同目标数降序, 前 40) ===")
    hist = {}
    for a, t, k in inimg:
        hist.setdefault(t & ~0xFFFF, set()).add(t)
    rows = sorted(hist.items(), key=lambda kv: -len(kv[1]))
    print("  块基址      不同目标数")
    for blk, s in rows[:40]:
        print("  0x%08X  %5d" % (blk, len(s)))
    print("  ... 共 %d 个 64KB 块被取到" % len(rows))

    for name, lo, hi in (("ART", ART_LO, ART_HI), ("UITEXT", UI_LO, UI_HI)):
        sel = [(a, t, k) for (a, t, k) in inimg if lo <= t < hi]
        print("")
        print("=== B. %s [0x%08X,0x%08X): %d 条, 不重复 %d 个 ==="
              % (name, lo, hi, len(sel), len(set(t for _, t, _ in sel))))
        seen = set()
        for a, t, k in sorted(sel, key=lambda x: x[1]):
            if t in seen:
                continue
            seen.add(t)
            fs = func_start(a)
            tag = ""
            if t == 0x029E1170:
                tag = "  <- glyph offset table"
            elif t == 0x029E1314:
                tag = "  <- glyph stream"
            elif t == 0x029E399C:
                tag = "  <- palette"
            print("  site 0x%08X (%s) -> 0x%08X%s   func 0x%08X" % (a, k, t, tag, fs or 0))
        if not sel:
            print("  (none)")


def part_c():
    print("")
    print("=== C. 含 str Rt,[Rn],#4 (32bpp 像素后变址存储) 的函数 ===")
    hits = {}
    n = len(data) // 4
    for i in range(n):
        w = W(data, i * 4)[0]
        if (w & 0x0FFF0FFF) == 0x04A00004:
            a = BASE + i * 4
            hits.setdefault(func_start(a), []).append(a)
    print("  不同函数: %d 个" % len(hits))
    rows = sorted(hits.items(), key=lambda kv: -len(kv[1]))
    print("  函数起点      命中数  前3地址")
    for fs, h in rows[:25]:
        if fs is None:
            continue
        extra = ""
        if fs == GLYPH_BLIT:
            extra = "  <- glyph_blit"
        if fs == DRAW_STRING:
            extra = "  <- draw_string"
        print("  0x%08X  %5d   %s%s" % (fs, len(h), ", ".join("0x%08X" % x for x in h[:3]), extra))


if __name__ == "__main__":
    part_a_and_b()
    part_c()
