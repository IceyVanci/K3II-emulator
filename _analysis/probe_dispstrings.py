
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
terms = [b"Lcd", b"LCD", b"BackLight", b"Backlight", b"Panel", b"panel", b"TFT", b"VGA",
         b"Disp", b"Display", b"DPU", b"Dpu", b"Lvds", b"GUIC", b"Gui", b"Screen",
         b"FrameBuffer", b"Vram", b"VRAM", b"Vsync", b"VSYNC", b"Raster"]
for t in terms:
    i=-1; n=0; first=[]
    while True:
        i = img.find(t, i+1)
        if i<0: break
        n += 1
        if len(first) < 3: first.append(BASE+i)
    print("%-12r %4d  %s" % (t, n, ["%08X"%a for a in first]))
