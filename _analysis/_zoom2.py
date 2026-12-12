import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image
im = Image.open("_analysis/_shot_repaint.png").convert("RGB")
crop = im.crop((0, 60, 46, 380)).resize((46 * 6, 320 * 6), Image.NEAREST)
crop.save("_analysis/_zoom_left2.png")
print("saved", crop.size)
