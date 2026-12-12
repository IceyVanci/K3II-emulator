# -*- coding: utf-8 -*-
"""R04 静态第 5 步：用「函数序言密度」切出代码页，再只在代码页里做取址扫描。

为什么不用「能否解码」：ARM 里随机 32 位字大部分也能解码，区分度差（上一轮 map.py 证明了）。
这里用 push{...,lr}（stmdb sp!,{...}) 的出现密度：真代码里平均每 100~200 字节就有一个函数序言，
数据区几乎为 0。判据清晰、可复核。

输出两块：
  A. 代码页区间表（4KB 页级）
  B. 只在代码页里统计 LDR 字面量 / ADR 取到的数据地址 → 按 64KB 汇总 + 资源区/UI 块专项
只读镜像。用法：py _analysis/m23_icon_map2.py
"""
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


def page_prologues(addr):
    off = addr - BASE
    chunk = data[off:off + 0x1000]
    n = 0
    for o in range(0, len(chunk) - 3, 4):
        w = struct.unpack_from("<I", chunk, o)[0]
        if (w & 0xFFFF4000) == 0xE92D4000:      # stmdb sp!,{...,lr}
            n += 1
    return n


def main():
    print("镜像 %d 字节 基址 0x%08X" % (len(data), BASE))
    pages = {}
    a = BASE
    total_pages = 0
    while a < END:
        pages[a] = page_prologues(a)
        a += 0x1000
        total_pages += 1

    code_pages = set(p for p, n in pages.items() if n >= 1)
    print("4KB 页总数 %d，其中含函数序言的页 %d (%.1f%%)"
          % (total_pages, len(code_pages), 100.0 * len(code_pages) / total_pages))

    # 合并成区间（允许中间夹 1 页空洞）
    keys = sorted(code_pages)
    ranges = []
    s = prev = keys[0]
    for k in keys[1:]:
        if k - prev <= 0x2000:
            prev = k
        else:
            ranges.append((s, prev + 0x1000))
            s = prev = k
    ranges.append((s, prev + 0x1000))
    print("")
    print("=== A. 代码区间（按 4KB 页序言密度合并，最多夹 1 页空洞） ===")
    for s, e in ranges:
        print("  0x%08X - 0x%08X  (%6d B)" % (s, e, e - s))

    # ---- B: 只在这些区间内做取址扫描 ----
    print("")
    print("=== B. 代码页内 LDR/ADR 取到的数据地址 ===")
    refs = []
    for i in range(len(data) // 4):
        a = BASE + i * 4
        if (a & ~0xFFF) not in code_pages:
            continue
        w = W(data, i * 4)[0]
        if (w >> 28) == 0xF:
            continue
        if (w & 0x0F7F0000) == 0x051F0000:
            imm = w & 0xFFF
            u = (w >> 23) & 1
            pool = a + 8 + (imm if u else -imm)
            if BASE <= pool <= END - 4:
                refs.append((a, W(data, pool - BASE)[0], "ldr"))
        elif (w & 0x0FFF0000) == 0x028F0000:
            refs.append((a, a + 8 + (w & 0xFFF), "adr+"))
        elif (w & 0x0FFF0000) == 0x024F0000:
            refs.append((a, a + 8 - (w & 0xFFF), "adr-"))
    print("  取址指令 %d 条" % len(refs))
    tgt = {}
    for a, t, k in refs:
        if BASE <= t < END:
            tgt.setdefault(t, []).append(a)
    print("  落在镜像内的不同目标 %d 个" % len(tgt))

    print("")
    print("  --- 目标按 64KB 汇总（目标数降序，前 30）---")
    hist = {}
    for t in tgt:
        hist.setdefault(t & ~0xFFFF, set()).add(t)
    for blk, s in sorted(hist.items(), key=lambda kv: -len(kv[1]))[:30]:
        print("    0x%08X  %5d" % (blk, len(s)))

    print("")
    print("  --- 目标落在 0x02900000-0x03010000 的（高 ROM 资源区），按 64KB 汇总 ---")
    hi = sorted(t for t in tgt if 0x02900000 <= t)
    hi_hist = {}
    for t in hi:
        hi_hist.setdefault(t & ~0xFFFF, set()).add(t)
    for blk in sorted(hi_hist):
        print("    0x%08X  %5d" % (blk, len(hi_hist[blk])))
    print("    合计目标 %d 个" % len(hi))

    for name, lo, hi2 in (("美术资源区", ART_LO, ART_HI), ("UI 文本块", UI_LO, UI_HI)):
        sel = sorted(t for t in tgt if lo <= t < hi2)
        print("")
        print("  --- %s [0x%08X,0x%08X)：代码取到的地址 %d 个 ---" % (name, lo, hi2, len(sel)))
        for t in sel:
            for site in tgt[t]:
                fs = None
                x = site - 4
                while x >= max(BASE, site - 0x2000):
                    ww = W(data, x - BASE)[0]
                    if (ww & 0xFFFF4000) == 0xE92D4000:
                        fs = x
                        break
                    x -= 4
                tag = ""
                if t == 0x029E1170: tag = "  <- 字形偏移表"
                elif t == 0x029E1314: tag = "  <- 字形命令流"
                elif t == 0x029E399C: tag = "  <- 调色板"
                print("      0x%08X 取 -> 0x%08X%s  函数 0x%08X" % (site, t, tag, fs or 0))


if __name__ == "__main__":
    main()