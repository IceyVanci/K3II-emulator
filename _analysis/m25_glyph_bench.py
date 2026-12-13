# -*- coding: utf-8 -*-
"""R4：字形缓存基准 —— 全直调 vs 字形缓存渲染一页（5 行 × 15 列，各 3 次取中位数）。

【口径先说清楚，别把"重画"读成"首帧"】
  * 全直调：一页 5 行 = 5 次 draw_string（固件按行排版，本机约 330–350 ms/行）；
  * 字形缓存：**第一次**要把每个不同的 (字符, 前景, 背景) 各画一次 —— 冷填充比直调还贵；
    之后同一页重画只是字节拷贝。所以这里的"倍数"比的是**重画**这一侧，
    冷填充成本与回本帧数单独打印，不把"首帧变慢"藏起来。
  * 像素验收：两条路径的整页 32bpp 缓冲**逐字节比较**，差异像素必须 0
    （本脚本每次运行都重验，不引用历史数据；依据见 k3ii/ui/glyph_cache.py 文件头）。

用法： & "<python>" _analysis/m25_glyph_bench.py
"""

import os
import statistics
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import profiles                                                   # noqa: E402
from k3ii.host.fwtext import FirmwareText                         # noqa: E402
from k3ii.ui.glyph_cache import BPP, CELL_H, GlyphCache           # noqa: E402

STRIDE = 384            # 16 格宽（固件列是 1 基，实际只能用 15 格，见 fwtext 文件头）
COLS = 15
LINES = 5
SAMPLES = 3
PAGE_BYTES = STRIDE * CELL_H * LINES * BPP
CELLS = COLS * LINES
FRAMES = 10             # 演示用的稳态帧数（用来算总账）

# 一页 5 行 × 15 列：标题 + 3 个灰条目 + 1 个反显选中项（配色用固件调色板索引）。
_RAW = [
    ("PENTAX K-3 II", 6, 0),      # 青字黑底
    ("Date Format", 10, 0),       # 灰字黑底
    ("World Time", 10, 0),
    ("Composite Mode", 0, 7),     # 选中反显：黑字白底
    ("Text Size", 10, 0),
]
ROWS = [(text.ljust(COLS)[:COLS], fg, bg) for text, fg, bg in _RAW]


def render_direct(ft):
    "全直调：每行一次 draw_string，固件自己排版；返回整页 32bpp 缓冲。"
    buf = None
    for i, (text, fg, bg) in enumerate(ROWS):
        buf = ft.draw(text, 0, i, lines=LINES, stride=STRIDE,
                      color=fg, bg=bg, clear=(i == 0))
    return buf


def render_cached(cache):
    "字形缓存：整页由 24×48 单元拼出来；命中只做字节拷贝，不再调固件。"
    page = bytearray(PAGE_BYTES)
    for i, (text, fg, bg) in enumerate(ROWS):
        cache.blit_text(page, 0, i, text, fg, bg, stride=STRIDE)
    return bytes(page)


def timeit(fn, n=SAMPLES):
    out, ts = None, []
    for _ in range(n):
        t0 = time.perf_counter()
        out = fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    return out, ts


def main():
    image = os.path.join(HERE, "p0_image.bin")
    ckpt = os.path.join(ROOT, "_checkpoints", "boot.k3s")
    if not (os.path.exists(image) and os.path.exists(ckpt)):
        print("跳过：缺少 _analysis/p0_image.bin 或 _checkpoints/boot.k3s（只读，不生成）")
        return 0

    t0 = time.perf_counter()
    cpu, prof = profiles.build("P-resume")
    print("轮廓 P-resume（%s）；建立 %.0f ms"
          % (prof["note"], (time.perf_counter() - t0) * 1000.0))

    ft = FirmwareText(cpu, stride=STRIDE, size=0x80000)
    # 同一个 drawer 给两条路径用：字形分支把单字画进它自己的临时区（尺寸够，互不残留）。
    cache = GlyphCache.with_drawer(ft, stride=STRIDE)
    unique = len({(ch, fg, bg) for text, fg, bg in ROWS for ch in text})
    print("页面 %d×%d px：%d 行 × %d 列 = %d 格；唯一 (字符,前景,背景) 组合 %d 个"
          % (STRIDE, CELL_H * LINES, LINES, COLS, CELLS, unique))

    # ---- 1) 像素验收：先直调一页（顺带把固件路径预热），再让字形缓存冷填充一页 ----
    direct_page, _ = timeit(lambda: render_direct(ft), 1)
    cached_cold, t_cold = timeit(lambda: render_cached(cache), 1)
    diff = sum(1 for i in range(0, PAGE_BYTES, BPP)
               if direct_page[i:i + BPP] != cached_cold[i:i + BPP])
    print("\n== 1) 像素验收（缓存不能改变画面）==")
    print("   全直调 vs 字形缓存：差异像素 %d / %d → %s"
          % (diff, PAGE_BYTES // BPP, "逐字节相同" if diff == 0 else "**不一致**"))

    cold_ms = t_cold[0]

    # ---- 2) 耗时：各 3 次取中位数 ----
    _, t_direct = timeit(lambda: render_direct(ft), SAMPLES)
    before = cache.stats()
    _, t_cached = timeit(lambda: render_cached(cache), SAMPLES)
    after = cache.stats()
    md = statistics.median(t_direct)
    mc = statistics.median(t_cached)
    mult = (md / mc) if mc > 0 else float("inf")
    print("\n== 2) 耗时（各 %d 次取中位数）==" % SAMPLES)
    print("   全直调（每页 5 次 draw_string）  中位 %8.1f ms   样本 %s"
          % (md, [round(v, 1) for v in t_direct]))
    print("   字形缓存重画（全命中，纯拷贝）   中位 %8.1f ms   样本 %s"
          % (mc, [round(v, 1) for v in t_cached]))
    print("   → 倍数（全直调 / 字形缓存重画） %.1f×" % mult)

    # ---- 3) 冷填充与回本：不把首帧变慢藏起来 ----
    others = cold_ms + mc * (FRAMES - 1)
    print("\n== 3) 冷填充与回本 ==")
    print("   冷填充一次（每个唯一组合调一次固件） %8.1f ms"
          "（%d 格 → %d 次固件调用，其中 %d 格是同一组合的重复）"
          % (cold_ms, CELLS, unique, CELLS - unique))
    per_glyph = cold_ms / unique if unique else 0.0
    if cold_ms <= md:
        print("   冷填充 vs 直调一页：%.1f ms vs %.1f ms（每字 %.1f ms × %d 个组合）"
              "→ 首帧就不亏" % (cold_ms, md, per_glyph, unique))
    else:
        payback = cold_ms / (md - mc) if md > mc else float("inf")
        print("   冷填充比直调一页贵 %.1f ms（每字 %.1f ms × %d 个组合）→ 回本 ≈ %.2f 帧"
              % (cold_ms - md, per_glyph, unique, payback))
    print("   %d 帧总账：全直调 %.1f s vs 字形缓存 %.1f s（%.1f×）"
          % (FRAMES, md * FRAMES / 1000.0, others / 1000.0, (md * FRAMES) / others))

    # ---- 4) 统计（诚实：命中率与调用次数都打印）----
    print("\n== 4) 缓存统计 ==")
    print("   3 次重画新增：hits +%d / misses +%d / draws +%d"
          % (after["hits"] - before["hits"], after["misses"] - before["misses"],
             after["draws"] - before["draws"]))
    print("   累计：hits %d / misses %d / draws %d / entries %d（唯一组合 %d）"
          % (after["hits"], after["misses"], after["draws"], after["entries"], unique))
    direct_pages = 1 + SAMPLES          # 像素验收 1 页 + 计时样本 3 页
    print("   固件 draw_string 总调用 %d 次（全直调 %d 次/页 × %d 页 + 字形冷填充 %d 次）"
          % (ft.calls, len(ROWS), direct_pages, unique))
    if diff != 0:
        print("\n失败：字形缓存拼出来的页与现画不一致（见上），不接受任何加速结论。")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
