# -*- coding: utf-8 -*-
r"""m76：重生成 Control Panel 三变体预览（A 不动；新增 LV/C + 三屏合图）。

用法：& $PY _analysis\m76_refresh_panel_variants.py
输出（docs/images）：k3ii-realscreen-panel.png（A，e0759a4e8bcd）、
  k3ii-realscreen-panel-lv.png（dcf0486b6de0）、k3ii-realscreen-panel-c.png（acf18b8f0e38）、
  k3ii-realscreen-panel-variants.png（A/LV/C 横排合图，宿主绘制示意非固件像素）。
"""
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont, ImageFont  # noqa: E402,F401
from k3ii.ui import realscreen as R  # noqa: E402

OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
PANELS = [("A mode (24/28; m73)", R.render_panel(), "k3ii-realscreen-panel.png"),
          ("Live View panel (24/28; m76)", R.render_panel_lv(), "k3ii-realscreen-panel-lv.png"),
          ("C mode (20/28; m76)", R.render_panel_c(), "k3ii-realscreen-panel-c.png")]

def main():
    for label, im, fname in PANELS:
        p = OUT / fname
        im.save(p)
        print("wrote %s (%d B, sha %s)" % (fname, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()[:12]))
    W, H, pad, top, foot = 480, 320, 8, 26, 24
    comp = Image.new("RGB", (W * 3 + pad * 4, H + pad * 2 + top + foot), (12, 12, 12))
    d = ImageDraw.Draw(comp)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 13)
        small = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 11)
    except Exception:
        font = small = ImageFont.load_default()
    for i, (label, im, _f) in enumerate(PANELS):
        x, y = pad + i * (W + pad), top + pad
        comp.paste(im, (x, y))
        d.text((x, y - top + 5), label, font=font, fill=(220, 220, 220))
    d.text((pad, comp.size[1] - foot + 4),
           "Control Panel variants: host-drawn schematic (PIL) - manual print p.12 / PDF p.14 screens (A / Live View / C) - example values / approximations - not firmware pixels - 4WL/4WR cycling is host demo",
           font=small, fill=(170, 170, 170))
    cp = OUT / "k3ii-realscreen-panel-variants.png"
    comp.save(cp)
    print("wrote %s (%s, sha %s)" % (cp.name, comp.size, hashlib.sha256(cp.read_bytes()).hexdigest()[:12]))

if __name__ == "__main__":
    main()
