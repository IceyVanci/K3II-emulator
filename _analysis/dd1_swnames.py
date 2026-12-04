
"""列出镜像里所有 SW_* / KEY_* 名字（按键命名表）。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
pat=re.compile(rb"(?:SW_|KEY_|BTN_)[A-Z0-9_]{2,20}")
seen=collections.OrderedDict()
for m in pat.finditer(IMG):
    s=m.group().decode('latin1')
    if s not in seen: seen[s]=BASE+m.start()
print("SW_/KEY_/BTN_ 名字共 %d 个："%len(seen))
for s,a in list(seen.items())[:60]:
    print("   0x%08X  %s"%(a,s))
