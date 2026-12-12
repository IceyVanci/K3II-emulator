# -*- coding: utf-8 -*-
"""R04 静态第 8 步（修正版）：像素写入普查 + 放宽的 (w,h,off) 表搜索。

修正 1：后变址存储的掩码之前把 Rn 位也纳入了比较，导致 glyph_blit 自己都判不出来。
        str Rt,[Rn],#4 的正确判据：(w & 0x0FF00FFF) == 0x04800004（Rn 在 bits19-16 要屏蔽）。
修正 2：表搜索放宽到多种字段顺序 / 16 位字段 / 相对偏移，看是否真的一个都没有。

只读镜像。用法：py _analysis/m23_icon_census.py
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


def func_start(site, back=0x2000):
    x = site - 4
    lo = max(BASE, site - back)
    while x >= lo:
        if (W(data, x - BASE)[0] & 0xFFFF4000) == 0xE92D4000:
            return x
        x -= 4
    return None


STORE_FORMS = [
    ("str Rt,[Rn],#4", lambda w: (w & 0x0FF00FFF) == 0x04800004),
    ("str Rt,[Rn,Rm,lsl#2]", lambda w: (w & 0x0FF00FF0) == 0x07800110),
    ("strh Rt,[Rn],#2", lambda w: (w & 0x0FF00FFF) == 0x00C00002),
]


def part_a():
    print("=== A. 像素写入候选（各种 32bpp/16bpp 存储形态）===")
    for name, pred in STORE_FORMS:
        hits = {}
        for i in range(len(data) // 4):
            w = W(data, i * 4)[0]
            if (w >> 28) == 0xF:
                continue
            if pred(w):
                hits.setdefault(func_start(BASE + i * 4), []).append(BASE + i * 4)
        rows = [(fs, h) for fs, h in sorted(hits.items(), key=lambda kv: -len(kv[1]))
                if fs is not None]
        print("")
        print("  -- %-22s 命中函数 %d 个（列 >=2 处的）--" % (name, len(rows)))
        shown = 0
        for fs, h in rows:
            if len(h) < 2 and fs not in (GLYPH_BLIT, DRAW_STRING):
                continue
            tag = ""
            if fs == GLYPH_BLIT:
                tag = "  <- glyph_blit"
            elif fs == DRAW_STRING:
                tag = "  <- draw_string"
            print("    0x%08X  %3d 处  首3: %s%s" % (fs, len(h),
                  ", ".join("0x%08X" % x for x in h[:3]), tag))
            shown += 1
            if shown >= 12:
                break


def part_b():
    print("")
    print("=== B. 放宽后的 (w,h,offset) 表搜索 ===")
    refmap = set()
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
                refmap.add(W(data, pool - BASE)[0])
        elif (w & 0x0FFF0000) == 0x024F0000:
            refmap.add(a + 8 + (w & 0xFFF))
        elif (w & 0x0FFF0000) == 0x022F0000:
            refmap.add(a + 8 - (w & 0xFFF))

    def scan(fieldfmt, order, label, min_entries=4, wmax=512):
        n = 12 if fieldfmt == "<III" else 6
        stride = n
        un = struct.Struct(fieldfmt).unpack_from
        res = []
        cnt = 0
        for i in range((len(data) - 4 * stride) // 4):
            base = BASE + i * 4
            ok = True
            cnt_e = 0
            prev = -1
            first = None
            while cnt_e < 32:
                o = i * 4 + cnt_e * stride
                if o + stride > len(data):
                    ok = False
                    break
                f = un(data, o)
                if order == "who":
                    w, h, off = f
                elif order == "owh":
                    off, w, h = f
                else:
                    off, h, w = f
                if not (1 <= w <= wmax and 1 <= h <= wmax):
                    break
                if fieldfmt == "<III":
                    if not (BASE <= off < END):
                        ok = False
                        break
                else:
                    if off > END - BASE:      # 16 位偏移按「相对区首」理解，这里只做上界
                        ok = False
                        break
                if first is None:
                    first = off
                if off < prev:
                    ok = False
                    break
                prev = off
                cnt_e += 1
            if not ok or cnt_e < min_entries:
                continue
            table_end_off = i * 4 + cnt_e * stride
            res.append((base, cnt_e, first, BASE + table_end_off))
        used = [r for r in res if r[0] in refmap or (r[0] + 4) in refmap]
        print("  %-28s 候选 %5d 个，其中被代码取到 %d 个" % (label, len(res), len(used)))
        for b, c, fo, te in used[:8]:
            print("      表 0x%08X %d 条 first_off=0x%08X 表尾=0x%08X" % (b, c, fo, te))
        return res

    scan("<III", "who", "32位 (w,h,off)")
    scan("<III", "owh", "32位 (off,w,h)")
    scan("<III", "owh2", "32位 (off,h,w)")
    scan("<HHH", "who", "16位 (w,h,off)")
    scan("<HHH", "owh", "16位 (off,w,h)")

    # 结构候选出现的位置分布（前 10 个 32 位 who 候选）
    res = scan("<III", "who", "32位 (w,h,off) · 明细", min_entries=6)
    print("  --- 前 10 个 32 位 who 候选（不看引用）---")
    for b, c, fo, te in res[:10]:
        print("      表 0x%08X %2d 条 first_off=0x%08X" % (b, c, fo))


if __name__ == "__main__":
    part_a()
    part_b()
