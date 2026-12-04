
"""把镜像里所有 IO_* 形式的块名挖出来——Milbeaut 风格命名，能直接给出地址语义。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
pat=re.compile(rb"IO_[A-Za-z0-9_]{2,40}")
seen=collections.OrderedDict()
for m in pat.finditer(IMG):
    full=m.group().decode("ascii", "replace")
    key=full.split(".")[0]
    if key not in seen:
        seen[key]=(BASE+m.start(), full[:70])
print("不同的 IO_* 块名: %d 个"%len(seen))
print("")
for k,(a,full) in seen.items():
    print("  %-18s @0x%08X   %s"%(k,a,full))
