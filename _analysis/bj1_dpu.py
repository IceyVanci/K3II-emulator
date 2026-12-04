import re
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
KEYS=[b"DPU",b"OSD",b"VSC",b"LCDC",b"MENU",b"Menu"]
rows=[]
seen=set()
for m in re.finditer(rb"[ -~]{4,}", IMG):
    s=m.group()
    if not any(k in s for k in KEYS): continue
    t=s.decode("ascii","replace")
    if t in seen: continue
    seen.add(t)
    rows.append((BASE+m.start(), t))
print("DPU/OSD/MENU-ish strings: %d" % len(rows))
for a,t in rows[:70]:
    print("   0x%08X  %s" % (a,t))
