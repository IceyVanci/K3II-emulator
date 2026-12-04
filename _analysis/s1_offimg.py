# -*- coding: utf-8 -*-
"""s1_offimg: find ARM BL sites whose target is outside the 0x02000000 image (linked-away module)."""
import struct, collections
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
n = N // 4
words = struct.unpack_from("<%dI" % n, data, 0)
off = collections.Counter()
sites = collections.defaultdict(list)
for k, w in enumerate(words):
    if (w & 0x0E000000) != 0x0A000000:
        continue
    a = BASE + k * 4
    o = w & 0x00FFFFFF
    if o & 0x00800000:
        o -= 0x01000000
    tgt = a + 8 + (o << 2)
    if BASE <= tgt < BASE + N:
        continue
    off[tgt & 0xFFF00000] += 1
    sites[tgt & 0xFFF00000].append((a, tgt))
print("BL sites with out-of-image target: %d, grouped by 1MiB page:" % sum(off.values()))
for page, c in off.most_common(20):
    print("   target page 0x%08X : %d sites" % (page, c))
print("--- all sites (site -> target) ---")
for page in sorted(sites):
    print(" page 0x%08X" % page)
    for (a, t) in sites[page][:80]:
        print("    0x%08X -> 0x%08X" % (a, t))