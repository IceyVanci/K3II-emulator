# -*- coding: utf-8 -*-
"""m60/m61：生成 docs/images 的 Playback 组预览图（8 屏 480×320 + 3 列合图）。

来源 = k3ii/ui/realscreen.py 的 render_pb_*（宿主绘制示意；回放画面是占位；非固件像素）。
用法：& $PY _analysis\m60_refresh_playback_previews.py
"""
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from k3ii.ui import realscreen as R  # noqa: E402

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

PAGES = [
    ("select", "Playback Info Display selection (5 modes, host demo)", R.render_pb_select(0), "k3ii-realscreen-pb-select.png"),
    ("hist", "Histogram Display (Brightness) · 14 fields", R.render_pb_hist("bright"), "k3ii-realscreen-pb-hist.png"),
    ("rgb", "RGB Histogram Display (R/G/B color = host hint)", R.render_pb_hist("rgb"), "k3ii-realscreen-pb-hist-rgb.png"),
    ("detail1", "Detailed Information Display · Still p1 (1–38)", R.render_pb_detail(1), "k3ii-realscreen-pb-detail-p1.png"),
    ("detail2", "Detailed Information Display · Still Page 2 (43–50 + echoes)", R.render_pb_detail(2), "k3ii-realscreen-pb-detail-p2.png"),
    ("movie", "Detailed Information Display · Movies (28 items; KEY91 host toggle)", R.render_pb_detail_movie(), "k3ii-realscreen-pb-detail-movie.png"),
    ("std", "Standard Information Display", R.render_pb_standard(), "k3ii-realscreen-pb-standard.png"),
    ("none", "No Information Display", R.render_pb_none(), "k3ii-realscreen-pb-none.png"),
]


def main():
    for _k, _label, im, fname in PAGES:
        p = OUT / fname
        im.save(p)
        print("wrote %s (%d B)" % (fname, p.stat().st_size))
    W, H, pad, top, foot = 480, 320, 8, 24, 22
    cols = 3
    rows = math.ceil(len(PAGES) / cols)
    comp = Image.new("RGB", (W * cols + pad * (cols + 1), H * rows + pad * (rows + 1) + top * rows + foot), (12, 12, 12))
    d = ImageDraw.Draw(comp)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 12)
        small = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 10)
    except Exception:
        font = small = ImageFont.load_default()
    for i, (_k, label, im, _f) in enumerate(PAGES):
        r, c = divmod(i, cols)
        x = pad + c * (W + pad)
        y = top + pad + r * (H + pad + top)
        comp.paste(im, (x, y))
        d.text((x, y - top + 5), label, font=font, fill=(220, 220, 220))
    d.text((pad, comp.size[1] - foot + 4),
           "All: host-drawn schematic (PIL) · playback image is a placeholder (no captured image) · manual example values · bars illustrative · not firmware pixels",
           font=small, fill=(170, 170, 170))
    cp = OUT / "k3ii-realscreen-playback.png"
    comp.save(cp)
    print("wrote %s (%s)" % (cp.name, comp.size))


if __name__ == "__main__":
    main()