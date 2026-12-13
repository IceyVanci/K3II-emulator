# -*- coding: utf-8 -*-
r"""A/B 实测：冷启动首访（首帧）——"现场让固件画" vs "从字形图集拼"。

【测量区间】
  机器已就绪 → 首帧像素完成。**不包括**建立机器（P-resume 约 1.3 s），因为这一段两条路径
  完全相同、与图集无关；也不包括 save_png / describe（同样两边都有）。
  B 组把「读图集（含指纹校验+解压+解析）+ 灌进 GlyphCache + 拼页」全部计入 —— 冷启动
  首访当然要付读盘的钱，不能只算拼页。

【像素判据（每次运行都重算）】
  1) 整页逐字节：A（现状：空字形缓存，整行直调固件）vs B（图集拼页）差异字节必须 0；
  2) B vs C（C = 内存版字形缓存冷填充后全命中重画）差异字节必须 0；
  3) 格子级全字符验收：把 103 个字符按固件排版一次画成整行，逐格裁下来与图集逐字节比。

【口径提醒】
  * A 组在计时前先跑一遍预热（把 unicorn TB 弄热），这是**对 A 最有利**的条件，B 不用固件；
  * 冷 TB 的第一次 A（A0）单独报一行，不混进中位数；
  * 机器上可能有别的重负载，所以 A/B 交替采样、同一进程同一机器同一页，不跨条件比。

用法：
  & "C:\...\Python313\python.exe" _analysis/atlas/atlas_bench.py            # 默认 5 组交替采样
  & "..." _analysis/atlas/atlas_bench.py --samples 9
"""

import argparse
import hashlib
import os
import statistics
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for _p in (ROOT, os.path.join(ROOT, "_analysis")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from k3ii.host.fwtext import FirmwareText                              # noqa: E402
from k3ii.ui import fwmenu                                             # noqa: E402
from k3ii.ui.frame_cache import PageFrameCache                          # noqa: E402
from k3ii.ui.glyph_atlas import (CELL_H, PRINTABLE, UI_COLOURS, GlyphAtlas,  # noqa: E402
                                 default_path, digest_image_file,
                                 make_fingerprint, renderer_digest)
from k3ii.ui.glyph_cache import (BPP, GlyphCache, col_x, crop_cell)      # noqa: E402

IMAGE = os.path.join(ROOT, "_analysis", "p0_image.bin")
CKPT = os.path.join(ROOT, "_checkpoints", "boot.k3s")
STRIDE = 384
PROFILE = "P-resume"

SYNTH_PAGE = [(text.ljust(15)[:15], fg, bg) for text, fg, bg in (
    ("PENTAX K-3 II", 6, 0), ("Parameter Adj.", 7, 0), (".. > Root", 10, 0),
    ("Date Format", 0, 7), ("World Time", 10, 0), ("Composite Mode", 10, 0),
    ("Text Size", 10, 0), ("AF Hold", 10, 0), ("AE Lock", 10, 0),
    ("ISO Auto", 10, 0), ("WB Mode", 10, 0), ("Drive Mode", 10, 0),
    ("Flash Mode", 10, 0), ("Metering", 10, 0), ("D-Range", 10, 0),
    ("Shutter", 10, 0), ("TICK 11402", 6, 0))]


def page_sha(buf):
    "短哈希，只用于报告里比对。"
    return hashlib.sha256(buf).hexdigest()[:16]


def diff_pixels(a, b):
    "32bpp 逐像素比较，返回 (差异像素数, 差异字节数)。"
    px = by = 0
    for i in range(0, min(len(a), len(b)), BPP):
        if a[i:i + BPP] != b[i:i + BPP]:
            px += 1
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            by += 1
    return px, by + abs(len(a) - len(b))


def new_frame(pal, glyph):
    fc = PageFrameCache(STRIDE, row_h=CELL_H, palette=pal)
    if glyph is not None:
        fc.glyph_cache = glyph
    return fc


def build_pages():
    "真实菜单页（根页/子页）+ 对齐 E44 口径的 17 行合成页。"
    stack = fwmenu.default_stack()
    root_rows = list(stack.page(hint="TICK 11402"))
    children = list(stack.current().children.values())
    if children:
        stack.push(children[0])
    sub_rows = list(stack.page(hint="TICK 11402"))
    return [("根页（真实 UI，%d 行）" % len(root_rows), root_rows, "root"),
            ("子页（真实 UI，%d 行）" % len(sub_rows), sub_rows, "sub"),
            ("17 行合成页（对齐 E44 口径）", SYNTH_PAGE, "synth")]


def check_cells(drawer, atlas):
    "格子级验收：整行直调固件 -> 逐格裁剪，与图集逐字节比。"
    total = bad = 0
    examples = []
    draws = 0
    for fg, bg in UI_COLOURS:
        for start in range(0, len(PRINTABLE), 15):
            chunk = PRINTABLE[start:start + 15]
            row = drawer.draw(chunk, 0, 0, lines=1, color=fg, bg=bg, clear=True)
            draws += 1
            for i, ch in enumerate(chunk):
                got = crop_cell(row, STRIDE, col_x(i))
                want = atlas.cells.get((ch, fg, bg))
                total += 1
                if want is None or got != want:
                    bad += 1
                    if len(examples) < 5:
                        examples.append((ch, fg, bg, "缺条目" if want is None else "位图不同"))
    return {"total": total, "bad": bad, "examples": examples, "draws": draws}


def main(argv=None):
    ap = argparse.ArgumentParser(description="字形图集 A/B 实测")
    ap.add_argument("--samples", type=int, default=5, help="交替采样组数（默认 5）")
    ap.add_argument("--e2e-samples", type=int, default=3,
                    help="端到端（含建立机器）采样组数（默认 3）")
    args = ap.parse_args(argv)
    if not (os.path.exists(IMAGE) and os.path.exists(CKPT)):
        print("跳过：缺少 _analysis/p0_image.bin 或 _checkpoints/boot.k3s")
        return 0
    path = default_path()
    if not os.path.exists(path):
        print("跳过：图集不存在 %s（先跑 _analysis/atlas/atlas_build.py）" % path)
        return 0

    import profiles

    t_all = time.perf_counter()
    t0 = time.perf_counter()
    cpu, prof = profiles.build(PROFILE)
    machine_ms = (time.perf_counter() - t0) * 1000.0
    drawer = FirmwareText(cpu, stride=STRIDE, size=0x80000)
    pal = fwmenu.palette()
    fp = make_fingerprint(image_sha16=digest_image_file(IMAGE),
                          renderer_digest=renderer_digest(cpu))
    pages = build_pages()

    print("轮廓            : %s" % PROFILE)
    print("镜像指纹        : %s / 渲染器摘要 %s" % (fp["image_sha16"], fp["renderer_digest"]))
    print("建立机器        : %.0f ms（两条路径共同开销，不计入 A/B 差）" % machine_ms)
    print("图集文件        : %s" % path)

    res = GlyphAtlas.load(path, expect=fp)
    if not res.ok:
        print("失败：图集不可用 reason=%r detail=%r（不接受任何加速结论）"
              % (res.reason, res.detail))
        return 1
    atlas = res.atlas
    print("图集载入        : %.1f ms（%d 条目，%d 字节/格，指纹校验通过）"
          % (res.load_ms, len(atlas), atlas.cell_bytes))

    print("")
    print("== 1) 格子级验收：103 字符 × %d 组配色，整行直调后逐格裁剪 vs 图集 =="
          % len(UI_COLOURS))
    t0 = time.perf_counter()
    cells = check_cells(drawer, atlas)
    cell_ms = (time.perf_counter() - t0) * 1000.0
    verdict = ("→ 图集与整行直调逐字节相同" if cells["bad"] == 0
               else "→ **不一致** %r" % (cells["examples"],))
    print("   比较 %d 格：不同 %d 格 %s" % (cells["total"], cells["bad"], verdict))
    print("   本段 %d 次固件 draw_string，%.0f ms" % (cells["draws"], cell_ms))

    print("")
    print("== 2) 整页验收（差异字节必须 0）==")
    page_ok = True
    page_bytes_sum = 0
    for name, rows, key in pages:
        fc_a = new_frame(pal, GlyphCache.with_drawer(drawer, stride=STRIDE))
        t0 = time.perf_counter()
        buf_a, drawn_a, cached_a = fc_a.render(drawer, rows, page_key=key)
        a_ms = (time.perf_counter() - t0) * 1000.0
        cache_b = GlyphCache.with_drawer(drawer, stride=STRIDE)
        t0 = time.perf_counter()
        primed = atlas.prime(cache_b)
        prime_ms = (time.perf_counter() - t0) * 1000.0
        fc_b = new_frame(pal, cache_b)
        t0 = time.perf_counter()
        buf_b, drawn_b, cached_b = fc_b.render(drawer, rows, page_key=key)
        b_ms = (time.perf_counter() - t0) * 1000.0
        cache_c = GlyphCache.with_drawer(drawer, stride=STRIDE)
        fc_c = new_frame(pal, cache_c)
        fc_c.render(drawer, rows, page_key=key)          # 冷填充（固件画）
        buf_c, _, _ = fc_c.render(drawer, rows, page_key=key)   # 全命中重画
        px_ab, by_ab = diff_pixels(buf_a, buf_b)
        px_bc, by_bc = diff_pixels(buf_b, buf_c)
        page_bytes_sum += by_ab
        page_ok = page_ok and (px_ab == 0 and by_ab == 0 and px_bc == 0 and by_bc == 0)
        print("   %s" % name)
        print("     页 %d 字节 sha=%s" % (len(buf_a), page_sha(buf_a)))
        print("     A vs B：差异 %d 像素 / %d 字节；B vs C（内存缓存版）：差异 %d 像素 / %d 字节"
              % (px_ab, by_ab, px_bc, by_bc))
        print("     行统计：A drawn=%d cached=%d（%.0f ms）｜B drawn=%d cached=%d（%.1f ms；灌入 %d 条 %.1f ms）"
              % (drawn_a, cached_a, a_ms, drawn_b, cached_b, b_ms, primed, prime_ms))

    print("")
    print("== 3) 计时（冷启动首访 = 机器就绪 -> 首帧像素完成）==")
    name0, rows0, key0 = pages[0]
    fc = new_frame(pal, GlyphCache.with_drawer(drawer, stride=STRIDE))
    t0 = time.perf_counter()
    fc.render(drawer, rows0, page_key=key0 + "-cold")
    a0_ms = (time.perf_counter() - t0) * 1000.0
    print("   A0 第一次画（TB 冷，单样本）          : %8.1f ms" % a0_ms)

    fc = new_frame(pal, GlyphCache.with_drawer(drawer, stride=STRIDE))
    fc.render(drawer, rows0, page_key="warm-a")
    warm_b = GlyphAtlas.load(path, expect=fp)
    cache_w = GlyphCache.with_drawer(drawer, stride=STRIDE)
    warm_b.atlas.prime(cache_w)
    new_frame(pal, cache_w).render(drawer, rows0, page_key="warm-b")

    def run_a(rows, key):
        fc = new_frame(pal, GlyphCache.with_drawer(drawer, stride=STRIDE))
        t = time.perf_counter()
        fc.render(drawer, rows, page_key=key)
        return (time.perf_counter() - t) * 1000.0

    def run_b(rows, key):
        t = time.perf_counter()
        r = GlyphAtlas.load(path, expect=fp)
        load_ms = (time.perf_counter() - t) * 1000.0
        cache = GlyphCache.with_drawer(drawer, stride=STRIDE)
        t = time.perf_counter()
        n = r.atlas.prime(cache)
        prime_ms = (time.perf_counter() - t) * 1000.0
        fc = new_frame(pal, cache)
        t = time.perf_counter()
        fc.render(drawer, rows, page_key=key)
        render_ms = (time.perf_counter() - t) * 1000.0
        return load_ms, prime_ms, render_ms, n

    report = {}
    for name, rows, key in pages:
        ta, tb, loads, primes, renders = [], [], [], [], []
        for i in range(args.samples):
            ta.append(run_a(rows, "%s-a%d" % (key, i)))
            load_ms, prime_ms, render_ms, _ = run_b(rows, "%s-b%d" % (key, i))
            loads.append(load_ms)
            primes.append(prime_ms)
            renders.append(render_ms)
            tb.append(load_ms + prime_ms + render_ms)
        report[name] = {"a": ta, "b": tb}
        ma, mb = statistics.median(ta), statistics.median(tb)
        cut = (1 - mb / ma) * 100.0 if ma else 0.0
        print("   %s" % name)
        print("     A %8.1f ms [%.1f–%.1f]   B %7.1f ms [%.1f–%.1f]   → 省 %.1f%%"
              % (ma, min(ta), max(ta), mb, min(tb), max(tb), cut))
        print("     B 分解：读图集 %.1f–%.1f（中位 %.1f）｜灌入 %.1f–%.1f｜拼页 %.2f–%.2f ms"
              % (min(loads), max(loads), statistics.median(loads),
                 min(primes), max(primes), min(renders), max(renders)))
        print("     样本 n=%d（A/B 交替，同一进程 / 同一机器 / 同一页）" % args.samples)

    # ---- 4) 端到端：把"建立机器"也算进去（最严格口径）----
    print("")
    print("== 4) 端到端冷启动（建立机器 + 首帧像素完成）==")
    print("   注：建立机器这一段两条路径完全相同，不归功于图集；这里只为给出最严格口径。")
    e2e = {}
    name0, rows0, key0 = pages[0]
    ta_e, tb_e = [], []
    for i in range(max(1, args.e2e_samples)):
        t = time.perf_counter()
        cpu2, _ = profiles.build(PROFILE)
        d2 = FirmwareText(cpu2, stride=STRIDE, size=0x80000)
        fc2 = new_frame(pal, GlyphCache.with_drawer(d2, stride=STRIDE))
        fc2.render(d2, rows0, page_key="e2e-a%d" % i)
        ta_e.append((time.perf_counter() - t) * 1000.0)

        t = time.perf_counter()
        cpu3, _ = profiles.build(PROFILE)
        d3 = FirmwareText(cpu3, stride=STRIDE, size=0x80000)
        fp3 = make_fingerprint(image_sha16=digest_image_file(IMAGE),
                               renderer_digest=renderer_digest(cpu3))
        r3 = GlyphAtlas.load(path, expect=fp3)
        cache3 = GlyphCache.with_drawer(d3, stride=STRIDE)
        r3.atlas.prime(cache3)
        new_frame(pal, cache3).render(d3, rows0, page_key="e2e-b%d" % i)
        tb_e.append((time.perf_counter() - t) * 1000.0)
    e2e[name0] = (ta_e, tb_e)
    ma_e, mb_e = statistics.median(ta_e), statistics.median(tb_e)
    print("   %-26s 端到端 %.0f ms → %.0f ms [A %.0f–%.0f / B %.0f–%.0f] → 省 %.1f%%（n=%d）"
          % (name0, ma_e, mb_e, min(ta_e), max(ta_e), min(tb_e), max(tb_e),
             (1 - mb_e / ma_e) * 100.0, len(ta_e)))

    ok = page_ok and cells["bad"] == 0
    print("")
    print("== 结论 ==")
    print("   像素验收：格子级不同 %d / %d 格；整页 A vs B 差异字节合计 %d"
          % (cells["bad"], cells["total"], page_bytes_sum))
    for name in report:
        a, b = report[name]["a"], report[name]["b"]
        ma, mb = statistics.median(a), statistics.median(b)
        print("   %-28s 中位 %.1f ms → %.1f ms，省 %.1f%%（n=%d）"
              % (name, ma, mb, (1 - mb / ma) * 100.0, len(a)))
    for name in e2e:
        a, b = e2e[name]
        ma, mb = statistics.median(a), statistics.median(b)
        print("   端到端（含建立机器）%-14s 中位 %.0f ms → %.0f ms，省 %.1f%%（n=%d）"
              % (name, ma, mb, (1 - mb / ma) * 100.0, len(a)))
    print("   总耗时 %.1f s" % (time.perf_counter() - t_all))
    print("   %s" % ("全部通过（像素逐字节相同）" if ok
                    else "**失败：像素不一致，不接受加速结论**"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
