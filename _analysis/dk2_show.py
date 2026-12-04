
"""dk2: 按地址范围打印 dk1 生成的反汇编片段。"""
import sys, os, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
lines = open(os.path.join(here, "dk1_switch.dis.txt"), encoding="utf-8").read().splitlines()
rows = []
for ln in lines:
    p = ln.split(None, 2)
    rows.append((int(p[0], 16), ln))

def show(a, b, title=""):
    print("=== %s  %08X..%08X ===" % (title, a, b))
    for addr, ln in rows:
        if a <= addr < b:
            print(ln)
    print()

import sys as _s
for spec in _s.argv[1:]:
    a, b, t = spec.split(":")
    show(int(a,16), int(b,16), t)
