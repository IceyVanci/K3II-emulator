# -*- coding: utf-8 -*-
"""把真窗口截图左右各裁掉 14 px（那里有未查清的文字残影），保留其余全部像素。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image
p = "docs/images/k3ii-ui-window.png"
im = Image.open(p).convert("RGB")
w, h = im.size
print("原图", w, h)
crop = im.crop((14, 0, w - 14, h))
crop.save(p)
print("裁剪后", crop.size, "已写回", p)
# 顺便报一下左右边缘还剩什么（非背景像素比例）
px = crop.load()
for x in (0, 1, 2, crop.size[0] - 1):
    nonbg = sum(1 for y in range(crop.size[1]) if px[x, y] != (17, 17, 17) and px[x, y] != (0, 0, 0))
    print("   列 %d 非背景像素 %d" % (x, nonbg))
