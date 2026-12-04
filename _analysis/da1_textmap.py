
"""全镜像 UI 文本普查：哪些区域集中了可读英文短语。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
pat=re.compile(rb"[A-Za-z][A-Za-z0-9 ,.'%/<>=:_()\[\]!?-]{5,}")
pg=collections.Counter(); samples=collections.defaultdict(list)
for m in pat.finditer(IMG):
    off=m.start(); a=BASE+off
    pg[a>>12]+=1
    if len(samples[a>>12])<6:
        samples[a>>12].append(m.group().decode('latin1')[:50])
print("可读英文短语最集中的 25 个 4KiB 页：")
for p_,n in pg.most_common(25):
    print("   0x%05X000  %4d 条   例: %s"%(p_,n," | ".join(samples[p_][:4])))
