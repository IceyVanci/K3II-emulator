
"""mockui.py —— 用固件自己的字库和文本库，合成一张 512x368 的模拟界面。"""
import sys, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,"_analysis")
from font_decode import decode

W,H=512,368
canvas=[[(0,0,0)]*W for _ in range(H)]   # 黑底

def put_text(s, x0, y0, color=(255,255,255), selcolor=(0,0,0), bg=None, selbg=(200,200,0)):
    x=x0
    for ch in s:
        o=ord(ch)
        if 0x20<=o<=0x86:
            rows=decode(ch)
        else:
            x+=24; continue
        for y,px in enumerate(rows):
            if y0+y>=H: break
            for k in range(min(24,len(px))):
                if x+k>=W: break
                v=px[k]
                if v==0: continue
                c=color
                a = 0 if v==3 else (1 if v==2 else 2)
                # 简单三档
                if a==2: c=color
                elif a==1: c=tuple(int(t*0.6) for t in color)
                else: c=tuple(int(t*0.3) for t in color)
                canvas[y0+y][x+k]=c
        x+=24
    return x

def fill_rect(x,y,w,h,c):
    for yy in range(max(0,y),min(H,y+h)):
        for xx in range(max(0,x),min(W,x+w)):
            canvas[yy][xx]=c

def png(path):
    def chunk(t,d):
        return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",W,H,8,2,0,0,0)
    rows=[bytes(sum((list(px) for px in row),[])) for row in canvas]
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))

# 顶部状态栏
fill_rect(0,0,W,56,(30,30,30))
put_text("PENTAX K-3 II",12,4)
# 标题
put_text("MENU",12,66,(255,255,255))
fill_rect(12,120,W-24,2,(120,120,120))
# 菜单项（选中项高亮）
items=["REC MODE","IMAGE QUALITY","AF MODE","AE METERING"]
y=132
for i,it in enumerate(items):
    if i==1:
        fill_rect(8,y-6,W-16,52,(200,200,0))
        put_text(it,20,y,(0,0,0))
    else:
        put_text(it,20,y)
    y+=46
# 底部提示
fill_rect(0,H-44,W,44,(30,30,30))
put_text("CANCEL",12,H-42)
put_text("ENTER",W-24*7+12,H-42)
png("_analysis/mockui.png")
print("已写 _analysis/mockui.png (%dx%d)"%(W,H))
