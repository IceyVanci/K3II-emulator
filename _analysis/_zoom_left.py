# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image
src = "docs/images/k3ii-ui-window.png"
im = Image.open(src).convert("RGB")
crop = im.crop((0, 100, 160, 300)).resize((480, 600), Image.NEAREST)
out = "_analysis/_left_edge.png"
crop.save(out)
print("saved", out, crop.size)
