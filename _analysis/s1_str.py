# -*- coding: utf-8 -*-
"""s1_str: find ASCII strings matching a pattern with addresses."""
import re, sys
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read()
pats = sys.argv[1:]
for p in pats:
    rx = re.compile(p.encode())
    n = 0
    for m in rx.finditer(data):
        a = BASE + m.start()
        s = data[m.start():m.start()+90]
        s = s.split(b"\x00")[0]
        try: txt = s.decode("ascii", "replace")
        except Exception: txt = "?"
        print("0x%08X: %r" % (a, txt))
        n += 1
        if n > 40: break
    print("-- %s: %d shown" % (p, n))
