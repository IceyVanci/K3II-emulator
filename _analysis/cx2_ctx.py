
"""看 MENU / Menu / icon / OK 这些串在镜像里的上下文。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def ctx(off,n=48):
    a=max(0,off-n); b=min(len(IMG),off+n)
    return IMG[a:b]
for kw in (b"MENU", b"Menu", b"icon", b"CANCEL", b"SHUTTER", b"LIVE"):
    print("=== %s ==="%kw.decode())
    i=0; shown=0
    while shown<6:
        j=IMG.find(kw,i)
        if j<0: break
        c=ctx(j)
        txt="".join(chr(x) if 32<=x<127 else "." for x in c)
        print("   0x%08X  ...%s..."%(BASE+j,txt))
        i=j+1; shown+=1
    print("")
