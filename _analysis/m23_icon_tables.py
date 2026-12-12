# -*- coding: utf-8 -*-
"""R04 静态第 7 步：两件事

  A. 32bpp 画笔普查（修正掩码版）。上一版把后变址存储的掩码算错了：
     str Rt,[Rn],#4 = 0xE48?0004 形态 → (w & 0x0FFF0FFF) == 0x04800004。
     把含该指令的函数全部列出，看除 glyph_blit 外还有谁在写像素。
  B. (w,h,offset) 三元组表搜索：全镜像扫，找「≥4 条连续、w/h 合理、offset 单调不减、
     且数据紧跟表尾」的结构；对每个候选检查其地址是否被代码取到。
     —— 这是任务书第 1 条要求的结构判据。

只读镜像。用法：py _analysis/m23_icon_tables.py
"""
import sys, os, struct

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p0_image.bin")
BASE = 0x02000000
data = open(IMG, "rb").read()
END = BASE + len(data)
W = struct.Struct("<I").unpack_from
GLYPH_BLIT = 0x0282A940
DRAW_STRING = 0x0282AC54


def code_pages():
    s = set()
    a = BASE
    while a < END:
        off = a - BASE
        for o in range(0, 0x1000 - 3, 4):
            if (struct.unpack_from("<I", data, off + o)[0] & 0xFFFF4000) == 0xE92D4000:
                s.add(a)
                break
        a += 0x1000
    return s


CP = code_pages()


def refs():
    out = []
    for i in range(len(data) // 4):
        a = BASE + i * 4
        if (a & ~0xFFF) not in CP:
            continue
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            u = (w >> 23) & 1
            pool = a + 8 + (imm if u else -imm)
            if BASE <= pool <= END - 4:
                out.append((a, W(data, pool - BASE)[0]))
        elif (w & 0x0FFF0000) == 0x024F0000:
            out.append((a, a + 8 + (w & 0xFFF)))
        elif (w & 0x0FFF0000) == 0x022F0000:
            out.append((a, a + 8 - (w & 0xFFF)))
    return out


def func_start(site, back=0x2000):
    x = site - 4
    lo = max(BASE, site - back)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


def part_a():
    print("=== A. 含后变址 4 字节存储 str Rt,[Rn],#4 的函数 ===")
    hits = {}
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w & 0x0FFF0FFF) == 0x04800004:
            a = BASE + i * 4
            hits.setdefault(func_start(a), []).append(a)
    print("  命中函数 %d 个" % len(hits))
    for fs, h in sorted(hits.items(), key=lambda kv: -len(kv[1]))[:20]:
        if fs is None:
            continue
        tag = ""
        if fs == GLYPH_BLIT:
            tag = "  <- glyph_blit"
        elif fs == DRAW_STRING:
            tag = "  <- draw_string"
        print("  0x%08X  %3d 处  首 5: %s%s" % (fs, len(h),
              ", ".join("0x%08X" % x for x in h[:5]), tag))

    print("")
    print("=== A2. 含后变址 1 字节存储 strb Rt,[Rn],#1 的函数（≥3 处）===")
    hits2 = {}
    for i in range(len(data) // 4):
        w = W(data, i * 4)[0]
        if (w & 0x0FFF0FFF) == 0x04800001:      # strb Rt,[Rn],#1
            hits2.setdefault(func_start(BASE + i * 4), []).append(BASE + i * 4)
    rows = [(fs, h) for fs, h in sorted(hits2.items(), key=lambda kv: -len(kv[1]))
            if fs is not None and len(h) >= 3]
    print("  命中函数 %d 个" % len(rows))
    for fs, h in rows[:15]:
        tag = "  <- glyph_blit" if fs == GLYPH_BLIT else ""
        print("  0x%08X  %3d 处  首 3: %s%s" % (fs, len(h),
              ", ".join("0x%08X" % x for x in h[:3]), tag))


def part_b():
    print("")
    print("=== B. (w,h,offset) 三元组表搜索 ===")
    refmap = {}
    for site, t in refs():
        if BASE <= t < END:
            refmap.setdefault(t, []).append(site)
    print("  代码取到的数据地址 %d 个（用于判定表是否被用到）" % len(refmap))

    cands = []
    nmax = len(data) // 4
    for i in range(nmax - 12):
        base = BASE + i * 4
        # 快速门槛：第一个字的 w 必须在 1..512，且第 2 个字 h 在 1..512
        w0 = W(data, i * 4)[0]
        if w0 < 1 or w0 > 512:
            continue
        h0 = W(data, i * 4 + 4)[0]
        if h0 < 1 or h0 > 512:
            continue
        n = 0
        prev = -1
        ok = True
        while n < 64:
            o = i * 4 + n * 12
            if o + 12 > len(data):
                ok = False
                break
            w = struct.unpack_from("<I", data, o)[0]
            h = struct.unpack_from("<I", data, o + 4)[0]
            off = struct.unpack_from("<I", data, o + 8)[0]
            if not (1 <= w <= 512 and 1 <= h <= 512):
                break
            if off > END or off < BASE:
                ok = False
                break
            if off < prev:
                ok = False
                break
            prev = off
            n += 1
        if not ok or n < 4:
            continue
        # 要求：偏移量的起点不早于表尾（数据紧跟表）
        first_off = struct.unpack_from("<I", data, i * 4 + 8)[0]
        table_end = base + n * 12
        if first_off < table_end:
            continue
        cands.append((base, n, first_off, table_end))
    print("  结构候选（≥4 条、w/h 1..512、offset 单调不减、offset>=表尾）: %d 个" % len(cands))
    used = [(b, n, fo, te) for (b, n, fo, te) in cands if b in refmap or (b + 4) in refmap]
    print("  其中表地址被代码直接取到的: %d 个" % len(used))
    for b, n, fo, te in used[:20]:
        print("    表 0x%08X  %d 条  offset0=0x%08X 表尾=0x%08X  引用点 %s"
              % (b, n, fo, te, ", ".join("0x%08X" % s for s in refmap.get(b, refmap.get(b + 4, []))[:3])))
    if not used:
        print("    （无）")
    print("  结构候选总量里，按表起始地址分布（前 15）:")
    for b, n, fo, te in cands[:15]:
        print("    0x%08X  %d 条  offset0=0x%08X" % (b, n, fo))


if __name__ == "__main__":
    part_a()
    part_b()
