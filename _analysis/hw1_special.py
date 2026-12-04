
"""渲染 0x7B..0x86 这几个特殊字形，人工识别它们是什么字母。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,"_analysis")
from font_decode import decode, png
codes=list(range(0x7B,0x87))
imgs=[decode(chr(c)) for c in codes]
H=max(len(r) for r in imgs)
W=24*len(codes)
canvas=[[255]*W for _ in range(H)]
for gi,rows in enumerate(imgs):
    for y,px in enumerate(rows):
        for x in range(min(24,len(px))):
            canvas[y][gi*24+x]=255-(px[x]*85)
png("_analysis/special_glyphs.png",W,H,canvas)
print("已写 _analysis/special_glyphs.png (%dx%d)"%(W,H))
print("对应码位:", " ".join("0x%02X"%c for c in codes))
for c,r in zip(codes,imgs):
    print("  0x%02X -> %d 行"%(c,len(r)))
