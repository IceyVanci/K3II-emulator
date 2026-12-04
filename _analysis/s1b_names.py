# -*- coding: utf-8 -*-
"""s1b_names: scan the WHOLE image for <len><name> RTTI name runs; list clusters."""
import re
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
rx = re.compile(rb"([0-9]{1,3})([A-Z][A-Za-z0-9_]{2,})")
hits = []
pos = 0
while pos < N:
    m = rx.search(data, pos)
    if not m:
        break
    if int(m.group(1)) == len(m.group(2)):
        hits.append((BASE + m.start(), m.group(2).decode()))
        pos = m.end()
    else:
        pos = m.start() + 1
print("name-like records in whole image:", len(hits))
# cluster by 4 KiB page runs
clusters = []
cur = [hits[0]] if hits else []
for a, nm in hits[1:]:
    if a - cur[-1][0] < 0x4000:
        cur.append((a, nm))
    else:
        clusters.append(cur); cur = [(a, nm)]
if cur: clusters.append(cur)
print("clusters:", len(clusters))
for c in clusters:
    print("  cluster 0x%08X..0x%08X  n=%d" % (c[0][0], c[-1][0], len(c)))
for c in clusters:
    if len(c) >= 5:
        print("--- cluster @0x%08X (%d) ---" % (c[0][0], len(c)))
        for a, nm in c[:40]:
            print("    0x%08X %s" % (a, nm))