import re
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
runs = [(BASE + m.start(), m.group().decode("ascii")) for m in re.finditer(rb"[\x20-\x7e]{4,}", img)]

def show(kw, limit=60, ci=True):
    v = [(a,s) for a,s in runs if (kw in s.lower() if ci else kw in s)]
    print("\n=== '%s' : %d runs ===" % (kw, len(v)))
    for a,s in v[:limit]:
        print("  0x%08X  %s" % (a, s[:120]))
    if len(v) > limit: print("  ... +%d more" % (len(v)-limit))

show("flash")
show("mbr")
show("fat")
show("disk")
show("card", 40)
