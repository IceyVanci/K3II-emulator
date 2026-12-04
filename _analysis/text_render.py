
"""text_render.py —— 用固件自己的字库渲染界面文本。"""
import sys, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,"_analysis")
from font_decode import decode, png

def render_text(s, path, scale=1):
    imgs=[]
    for c in s:
        o=ord(c)
        if 0x20<=o<=0x86: imgs.append(decode(c))
        else: imgs.append([[]])
    H=max([len(r) for r in imgs]+[1])
    W=max(1,24*len(s))
    canvas=[[255]*W for _ in range(H)]
    for gi,rows in enumerate(imgs):
        for y,px in enumerate(rows):
            for x in range(min(24,len(px))):
                if gi*24+x<W: canvas[y][gi*24+x]=255-(px[x]*85)
    if scale>1:
        canvas=[[canvas[y//scale][x//scale] for x in range(W*scale)] for y in range(H*scale)]
        W*=scale; H*=scale
    png(path,W,H,canvas)
    return H

if __name__=="__main__":
    tests=["PENTAX K-3 II","MENU","CANCEL","ENTER","Development Menu1"]
    for k,s in enumerate(tests):
        h=render_text(s,"_analysis/text_%d.png"%k)
        print("  %-20s -> %d 行, 已写 _analysis/text_%d.png"%(s,h,k))
    # 再从解出的界面文本里挑几条英文
    lines=[]
    try:
        cur=None
        for ln in open("_analysis/ui_strings_all.txt",encoding="utf-8"):
            ln=ln.rstrip("\n")
            if ln.startswith("====="):
                cur=ln
            elif ln.strip() and "EN" in (cur or ""):
                t=ln.split(":",2)[-1].strip()
                if t and all(0x20<=ord(c)<=0x86 for c in t) and 3<=len(t)<=22:
                    lines.append(t)
                if len(lines)>=5: break
    except Exception as e:
        print("读文本失败:",e)
    for i,s in enumerate(lines):
        h=render_text(s,"_analysis/uitext_%d.png"%i)
        print("  UI: %-24s -> %d 行, _analysis/uitext_%d.png"%(s,h,i))
