
"""渲染全部 103 个字形，做一张字库样本表。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,"_analysis")
from font_decode import decode, png
codes=list(range(0x20,0x87))
imgs=[decode(chr(c)) for c in codes]
COLS=16
CW=24; CH=50
rows=(len(codes)+COLS-1)//COLS
W=CW*COLS; H=CH*rows
canvas=[[255]*W for _ in range(H)]
for i,(c,gly) in enumerate(zip(codes,imgs)):
    gx=(i%COLS)*CW; gy=(i//COLS)*CH
    for y,px in enumerate(gly[:CH]):
        for x in range(min(24,len(px))):
            canvas[gy+y][gx+x]=255-(px[x]*85)
    # 分隔线
    for x in range(CW):
        if gx+x<W: canvas[gy+CH-1][gx+x]=200
png("_analysis/font_specimen.png",W,H,canvas)
print("已写 _analysis/font_specimen.png (%dx%d)，共 %d 个字形"%(W,H,len(codes)))
