
"""从解出的界面文本里找按键提示（[MENU]/[OK] 之类），推断物理按键集合。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img=open("_analysis/p0_image.bin","rb").read()
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
# 直接扫全文找方括号提示
pat=re.compile(r"\[([A-Za-z][A-Za-z0-9 /+_-]{1,15})\]")
cnt=collections.Counter()
# 用已解码的文本文件
for line in open("_analysis/ui_strings_all.txt",encoding="utf-8"):
    line=line.strip()
    if not line or line.startswith("#") or line.startswith("====="): continue
    for m in pat.finditer(line):
        cnt[m.group(1)]+=1
print("界面文本里出现的方括号按键提示：")
for k,n in cnt.most_common(30):
    print("   [%s] x%d"%(k,n))
