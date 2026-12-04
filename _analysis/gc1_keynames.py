
"""搜按键相关字符串（KEY / BUTTON / SW / 开关）与可能的按键表。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for pat_s in (rb"KEY[A-Z0-9_]{1,24}", rb"BUTTON[A-Z0-9_]{1,24}", rb"[A-Z_]{2,20}KEY[A-Z0-9_]{0,16}"):
    pat=re.compile(pat_s)
    seen={}
    for m in pat.finditer(IMG):
        s=m.group(0).decode("ascii","replace")
        seen.setdefault(s,[]).append(BASE+m.start())
    print("=== %s : %d 个去重 ==="%(pat_s.decode(),len(seen)))
    for s in sorted(seen)[:40]:
        print("   %-34s 0x%08X x%d"%(s,seen[s][0],len(seen[s])))
    print("")
