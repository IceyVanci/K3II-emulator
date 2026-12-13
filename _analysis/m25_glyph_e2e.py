# -*- coding: utf-8 -*-
"""R4 端到端：把字形缓存接到 PageFrameCache 之后，换页耗时到底降多少（真实固件）。

口径（别读错）：
  * "换页"= page_key 变、17 行全部需要重画 —— 这正是菜单里 S1/S2 进/退子页的情形；
  * 两条路径都开行级帧缓存（PageFrameCache），唯一差别是有没有挂 GlyphCache；
  * 像素逐字节比较，差异像素必须 0（本脚本每次运行都重验）。
"""
import os, statistics, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for _p in (ROOT, HERE):
    if _p not in sys.path: sys.path.insert(0, _p)
import profiles
from k3ii.host.fwtext import FirmwareText
from k3ii.ui.frame_cache import PageFrameCache
from k3ii.ui.glyph_cache import GlyphCache, CELL_H

STRIDE = 384
LINES = 17
SAMPLES = 3

def rows_of(page):
    out = []
    for i, (txt, fg, bg) in enumerate(page):
        sel = (i == 3)
        out.append((txt.ljust(15)[:15], fg, bg, sel))
    return out

PAGE_A = ([("PENTAX K-3 II", 6, 0), ("Parameter Adj.", 7, 0), (".. > Root", 10, 0),
           ("Date Format", 0, 7), ("World Time", 10, 0), ("Composite Mode", 10, 0),
           ("Text Size", 10, 0), ("AF Hold", 10, 0), ("AE Lock", 10, 0),
           ("ISO Auto", 10, 0), ("WB Mode", 10, 0), ("Drive Mode", 10, 0),
           ("Flash Mode", 10, 0), ("Metering", 10, 0), ("D-Range", 10, 0),
           ("Shutter", 10, 0), ("TICK 11402", 6, 0)])

PAGE_B = ([("PENTAX K-3 II", 6, 0), ("Root > Rec", 7, 0), (".. > Parameter Adj.", 10, 0),
           ("Composite Mode", 0, 7), ("Cross Process", 10, 0), ("HDR Capture", 10, 0),
           ("Pixel Shift", 10, 0), ("Lens Corr.", 10, 0), ("Diffraction", 10, 0),
           ("Distortion", 10, 0), ("Chromatic", 10, 0), ("Shading", 10, 0),
           ("Noise Reduc.", 10, 0), ("High ISO NR", 10, 0), ("Slow Shutter", 10, 0),
           ("Aspect Ratio", 10, 0), ("TICK 11402", 6, 0)])

def build(glyph):
    if glyph is None:
        return PageFrameCache(STRIDE, row_h=CELL_H)
    return PageFrameCache(STRIDE, row_h=CELL_H, glyph_cache=GlyphCache.with_drawer(_ft, stride=STRIDE))

def main():
    global _ft
    image = os.path.join(HERE, "p0_image.bin"); ckpt = os.path.join(ROOT, "_checkpoints", "boot.k3s")
    if not (os.path.exists(image) and os.path.exists(ckpt)):
        print("跳过：缺镜像或检查点"); return 0
    cpu, prof = profiles.build("P-resume")
    _ft = FirmwareText(cpu, stride=STRIDE, size=0x80000)
    rowsA, rowsB = rows_of(PAGE_A), rows_of(PAGE_B)

    res = {}
    for name, use_glyph in (("行级缓存（现状）", None), ("行级 + 字形缓存", True)):
        fc = build(use_glyph)
        t_first = []
        t0 = time.perf_counter(); bufA, _, _ = fc.render(_ft, rowsA, page_key="A"); t_first.append((time.perf_counter()-t0)*1000)
        t0 = time.perf_counter(); bufB, _, _ = fc.render(_ft, rowsB, page_key="B"); t_first.append((time.perf_counter()-t0)*1000)
        switch = []
        for k in range(SAMPLES):
            t0 = time.perf_counter(); fc.render(_ft, rowsA, page_key="A"); switch.append((time.perf_counter()-t0)*1000)
            t0 = time.perf_counter(); fc.render(_ft, rowsB, page_key="B"); switch.append((time.perf_counter()-t0)*1000)
        res[name] = {"f1": t_first, "switch": statistics.median(switch),
                     "A": bufA, "B": bufB,
                     "fc": fc.stats(),
                     "g": None if fc.glyph_cache is None else fc.glyph_cache.stats()}
        print("[%s] 首帧 A %.0f ms / 首帧 B %.0f ms；A<->B 换页中位 %.1f ms"
              % (name, t_first[0], t_first[1], res[name]["switch"]))

    a = res["行级缓存（现状）"]; b = res["行级 + 字形缓存"]
    same = (a["A"] == b["A"]) and (a["B"] == b["B"])
    print("\n像素验收：A 页 %s / B 页 %s → %s"
          % ("相同" if a["A"] == b["A"] else "不同", "相同" if a["B"] == b["B"] else "不同",
             "逐字节相同（%d 字节/页）" % len(a["A"]) if same else "**不一致**"))
    print("换页提速：%.1f ms → %.1f ms（%.1f×）"
          % (a["switch"], b["switch"], (a["switch"] / b["switch"]) if b["switch"] else float("inf")))
    print("字形缓存统计：%r" % (b["g"],))
    print("行缓存统计：现状 %r / 加字形 %r" % (a["fc"], b["fc"]))
    return 0 if same else 1

sys.exit(main())
