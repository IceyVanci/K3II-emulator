
import re
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def around(a,pre=48,post=64):
    o=a-BASE
    seg=IMG[max(0,o-pre):o+post]
    return re.sub(rb"[^ -~]", b".", seg).decode("ascii")
for kw in (b"Format",b"Cancel",b"Delete",b"Reset",b"Protect",b"Slideshow"):
    hits=[]
    i=0
    while True:
        j=IMG.find(kw,i)
        if j<0: break
        hits.append(BASE+j); i=j+1
    print("=== %s : %d 处 ==="%(kw.decode(),len(hits)))
    for a in hits[:6]:
        print("   0x%08X  …%s…"%(a,around(a)))
    print("")
