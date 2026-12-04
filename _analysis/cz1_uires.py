
"""0x02A78000-0x02A7A000 区域的可读串（疑似 UI 资源表）。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
a,b=0x02A78000-BASE,0x02A7A000-BASE
seg=IMG[a:b]
pat=re.compile(rb"[\x20-\x7e]{4,}")
n=0
for m in pat.finditer(seg):
    s=m.group().decode('latin1')
    print("   0x%08X  %s"%(0x02A78000+m.start(), s[:100]))
    n+=1
    if n>=70: break
print("（共显示 %d 条）"%n)
