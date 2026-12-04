
"""找按键名字表：镜像里有没有 SW_* / KEY_* / 按钮名之类的字符串。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
pats = [rb"SW_[A-Z0-9_]{2,24}", rb"KEY_[A-Z0-9_]{2,24}", rb"Switch[A-Z][A-Za-z0-9]{2,24}",
        rb"SWITCH_[A-Z0-9_]{2,24}", rb"[A-Z][A-Za-z]*Switch[A-Za-z]*"]
for p in pats:
    rx=re.compile(p)
    seen=collections.OrderedDict()
    for m in rx.finditer(IMG):
        s=m.group().decode("ascii","replace")
        if s not in seen: seen[s]=BASE+m.start()
        if len(seen)>=25: break
    print("=== %s : %d ==="%(p.decode(),len(seen)))
    for k,a in list(seen.items())[:25]:
        print("   %-28s @0x%08X"%(k,a))
    print("")
