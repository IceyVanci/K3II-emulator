
import re
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def strings(lo,hi,minlen=6,limit=400):
    seg=IMG[lo-BASE:hi-BASE]
    out=[]
    for m in re.finditer(rb"[ -~]{%d,}"%minlen, seg):
        s=m.group().decode("ascii","replace")
        out.append((lo+m.start(),s))
        if len(out)>=limit: return out
    return out
print("=== strings in UI region 0x02430000-0x02480000 (first 120) ===")
for a,s in strings(0x02430000,0x02480000,6,120):
    print("  0x%08X  %s"%(a,s))
