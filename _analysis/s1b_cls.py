# -*- coding: utf-8 -*-
"""s1b_cls: harvest class names from runtime strings across the image."""
import re, collections
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
rx = re.compile(rb"([A-Z][A-Za-z0-9_]{3,31})::([A-Za-z_~][A-Za-z0-9_]*)")
cnt = collections.Counter(); first = {}
for m in rx.finditer(data):
    k = (m.group(1).decode(), m.group(2).decode())
    cnt[k] += 1
    first.setdefault(k, BASE + m.start())
byclass = collections.defaultdict(list)
for (c, f), n in cnt.items():
    byclass[c].append((f, n, first[(c, f)]))
print("distinct Class::func tokens:", len(cnt), " classes:", len(byclass))
pat = re.compile("present|compose|layer|canvas|draw|render|scene|view|window|gui|unit|display|lvds|screen|frame", re.I | re.A)
key = [c for c in byclass if pat.search(c)]
print("--- presentation-ish classes:", len(key))
for c in sorted(key):
    print("   %-26s %s" % (c, [(f, n) for f, n, a in byclass[c]][:6]))
print("--- ALL classes (name, #funcs) ---")
for c in sorted(byclass):
    print("   %-26s %d  %s" % (c, len(byclass[c]), [f for f, n, a in byclass[c]][:5]))