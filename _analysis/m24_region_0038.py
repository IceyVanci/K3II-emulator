# -*- coding: utf-8 -*-
"""0x0038xxxx 的取证（收紧版）：只统计 4 对齐 + 落在 0x00380000-0x00400000 的字面量。"""
import json, os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read(); BASE = 0x02000000
hits = {}
for off in range(0, len(IMG) - 3, 4):
    v = struct.unpack_from("<I", IMG, off)[0]
    if 0x00380000 <= v < 0x00400000 and (v & 3) == 0:
        hits.setdefault(v, []).append(BASE + off)
print("4 对齐字面量落在 0x00380000-0x00400000：%d 个不同值" % len(hits))
for v in sorted(hits)[:15]:
    print("   0x%08X  %d 处  首 %s" % (v, len(hits[v]), [hex(a) for a in hits[v][:3]]))
print()
conf = json.load(open(os.path.join(ROOT, "k3ii", "board", "k3ii.json"), encoding="utf-8"))
devs = conf.get("devices") or []
print("板级设备 %d 个；覆盖 0x00300000-0x00400000 的：" % len(devs))
n = 0
for d in devs:
    b, s = d.get("base"), d.get("size") or 0
    if isinstance(b, str): b = int(b, 0)
    if b is None: continue
    if b < 0x00400000 and b + s > 0x00300000:
        print("   %-14s base=0x%08X size=0x%X" % (d.get("name"), b, s)); n += 1
if not n:
    print("   无")
print()
print("第二核 CODE_RANGES：", [(hex(a), hex(b)) for a, b in __import__("k3ii.engine.secondcore", fromlist=["x"]).CODE_RANGES])
