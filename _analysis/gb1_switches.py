
"""搜镜像里的 SW_ 开关名，推断物理按键集合。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
pat=re.compile(rb"SW_[A-Z0-9_]{2,30}")
hits=[]
for m in pat.finditer(IMG):
    s=m.group(0).decode("ascii","replace")
    hits.append((BASE+m.start(), s))
print("SW_ 开关名共 %d 处（去重）："%len(hits))
seen={}
for a,s in hits:
    seen.setdefault(s,[]).append(a)
for s in sorted(seen):
    print("   %-32s 首现 0x%08X  x%d"%(s,seen[s][0],len(seen[s])))
