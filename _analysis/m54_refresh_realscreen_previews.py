# -*- coding: utf-8 -*-
r"""m54：重生成 docs/images 的路线 A 预览图（4 屏 480×320 + 2×2 合图）。

来源 = k3ii/ui/realscreen.py 的 render_*（宿主绘制示意；非固件像素、非真机截图）。
用法：& $PY _analysis\m54_refresh_realscreen_previews.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from k3ii.ui import realscreen as R  # noqa: E402

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

PAGES = [
    ("status", "Status Screen", R.render_status(), "k3ii-realscreen-status.png"),
    ("panel", "Control Panel (A mode, 24/28 fields, host schematic)", R.render_panel(), "k3ii-realscreen-panel.png"),
    ("select", "Shooting Info Display selection (viewfinder)", R.render_info_select(), "k3ii-realscreen-select.png"),
    ("liveview", "Live View (host placeholder image)", R.render_liveview(), "k3ii-realscreen-liveview.png"),
]


def main():
    for _k, _label, im, fname in PAGES:
        p = OUT / fname
        im.save(p)
        print("wrote %s (%d B)" % (fname, p.stat().st_size))
    W, H, pad, top, foot = 480, 320, 8, 26, 24
    comp = Image.new("RGB", (W * 2 + pad * 3, H * 2 + pad * 3 + top * 2 + foot), (12, 12, 12))
    d = ImageDraw.Draw(comp)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 13)
        small = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 11)
    except Exception:
        font = small = ImageFont.load_default()
    pos = [(pad, top + pad), (pad * 2 + W, top + pad),
           (pad, top * 2 + pad * 2 + H), (pad * 2 + W, top * 2 + pad * 2 + H)]
    for (_k, label, im, _f), (x, y) in zip(PAGES, pos):
        comp.paste(im, (x, y))
        d.text((x, y - top + 5), label, font=font, fill=(220, 220, 220))
    d.text((pad, comp.size[1] - foot + 4),
           "All four: host-drawn schematic (PIL) · manual example values / layout approximations · not firmware pixels · not real camera images",
           font=small, fill=(170, 170, 170))
    cp = OUT / "k3ii-realscreen-four.png"
    comp.save(cp)
    print("wrote %s (%s)" % (cp.name, comp.size))


if __name__ == "__main__":
    main()