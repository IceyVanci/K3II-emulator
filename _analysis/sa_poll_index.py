# -*- coding: utf-8 -*-
"""Whole-image branch + prologue index (condition-agnostic).

BL  : (w & 0x0F000000) == 0x0B000000   (any cond, incl. cond!=1110)
B/BLX: (w & 0x0F000000) == 0x0A000000   (cond==0xF -> BLX imm)
target = addr + 8 + sign_extend(w & 0xFFFFFF) * 4
prologue push {..,lr}: (w & 0x0FFF0000) == 0x092D0000 and (w & 0x4000)
"""
import json, struct

BASE = 0x02000000
img = open("_analysis/p0_image.bin", "rb").read()
N = len(img)
words = struct.unpack_from("<%dI" % (N // 4), img, 0)

branches = []
prologues = []
cnt = {"BL": 0, "B": 0, "BLX": 0}
cond_hist = {}
for i, w in enumerate(words):
    a = BASE + i * 4
    key = w & 0x0F000000
    if key == 0x0B000000 or key == 0x0A000000:
        d = w & 0xFFFFFF
        if d & 0x800000:
            d -= 0x1000000
        tgt = (a + 8 + d * 4) & 0xFFFFFFFF
        cond = (w >> 28) & 0xF
        if key == 0x0B000000:
            kind = "BL"
        elif cond == 0xF:
            kind = "BLX"
        else:
            kind = "B"
        branches.append((a, tgt, kind, cond))
        cnt[kind] += 1
        cond_hist[cond] = cond_hist.get(cond, 0) + 1
    if (w & 0x0FFF0000) == 0x092D0000 and (w & 0x4000):
        prologues.append(a)

print("branches:", cnt, "total", len(branches))
print("cond histogram (0=E..14=AL,15=BLX):",
      {("%X" % k): v for k, v in sorted(cond_hist.items())})
print("prologues(push {...lr}, any cond):", len(prologues))

json.dump({"base": BASE, "size": N, "branches": branches, "prologues": prologues},
          open("_analysis/sa_poll_index.json", "w"), separators=(",", ":"))
print("wrote _analysis/sa_poll_index.json")
