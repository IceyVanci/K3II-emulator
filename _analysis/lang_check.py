
"""验证多语种文本渲染：从界面文本库挑法/德/西语样本渲染。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,"_analysis")
from text_render import render_text
samples=[]
cur=""
for ln in open("_analysis/ui_strings_all.txt",encoding="utf-8"):
    ln=ln.rstrip("\n")
    if ln.startswith("====="):
        cur=ln
        continue
    if not ln.strip(): continue
    t=ln.split(":",1)
    if len(t)!=2: continue
    body=t[1].strip()
    if not body or not all(0x20<=ord(c)<=0x86 for c in body): continue
    if 4<=len(body)<=18:
        for tag in ("FRA","DEU","ESP"):
            if tag in cur:
                samples.append((tag,body)); break
    if len({s[0] for s in samples})>=3: break
for i,(tag,s) in enumerate(samples):
    render_text(s,"_analysis/lang_%d.png"%i)
    print("  %s: %r -> _analysis/lang_%d.png"%(tag,s,i))
