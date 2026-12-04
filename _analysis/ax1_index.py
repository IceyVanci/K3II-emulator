import re, collections
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
WIN=0x10000
def printable(seg):
    out=[]
    for m in re.finditer(rb"[ -~]{6,}", seg):
        s=m.group().decode("ascii","replace").strip()
        if len(s)>=6: out.append(s)
    return out
print("%10s  %5s  %s" % ("window","count","sample strings"))
rows=[]
for off in range(0,len(IMG),WIN):
    seg=IMG[off:off+WIN]
    ss=printable(seg)
    if not ss: continue
    rows.append((BASE+off,len(ss),ss))
for a,n,ss in rows:
    uniq=[]
    for s in ss:
        if s not in uniq: uniq.append(s)
    pick=uniq[:6]
    print("  0x%08X  %5d  %s" % (a,n," | ".join(pick)))
