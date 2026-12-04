import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
KEYS=["DISP","OSD","LCD","PANEL","BACKLIGHT","LVDS","RGB","VSYNC","SCANOUT","FRAMEBUF"]
seen=set()
rows=[]
for m in re.finditer(rb"[ -~]{4,}", IMG):
    s=m.group().decode("ascii","replace")
    up=s.upper()
    if any(k in up for k in KEYS):
        a=BASE+m.start()
        if s in seen: continue
        seen.add(s)
        rows.append((a,s))
print("distinct display-related strings: %d" % len(rows))
for a,s in rows[:80]:
    print("   0x%08X  %s" % (a,s))
