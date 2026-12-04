
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
s=IMG.decode("latin-1")
for pat in [r"[A-Za-z0-9_]{0,20}Dpu[A-Za-z0-9_]{0,20}", r"[A-Za-z0-9_]{0,14}Ssio[A-Za-z0-9_]{0,14}",
            r"[A-Za-z0-9_]{0,14}SSIO[A-Za-z0-9_]{0,14}", r"[A-Za-z0-9_]{0,14}Sio[A-Za-z0-9_]{0,14}"]:
    print("=== %s ==="%pat)
    seen={}
    for m in re.finditer(pat, s):
        w=m.group(0)
        if len(w)>=5:
            a=BASE+m.start()
            seen.setdefault(w,[]).append(a)
    for w,addrs in sorted(seen.items(), key=lambda kv:-len(kv[1]))[:40]:
        print("  %-42s x%d  首位 0x%08X"%(w,len(addrs),addrs[0]))
