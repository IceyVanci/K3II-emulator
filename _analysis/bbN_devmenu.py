
import re
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def strings(lo,hi,minlen=4,limit=250):
    seg=IMG[lo-BASE:hi-BASE]
    out=[]
    for m in re.finditer(rb"[ -~]{%d,}"%minlen, seg):
        out.append((lo+m.start(),m.group().decode("ascii","replace")))
        if len(out)>=limit: break
    return out
print("=== dev-menu region 0x02835000-0x0283A000 ===")
for a,s in strings(0x02835000,0x0283A000,4,120):
    print("  0x%08X  %s"%(a,s))
