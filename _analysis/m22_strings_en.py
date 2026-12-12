# -*- coding: utf-8 -*-
"""R01：正确解码（c = stored + 0x1E）后，列出英文段的候选文案（带地址）。"""
import os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
SEG = (0x02E38F53, 0x02E50217)      # 之前标为「未识别16」，实为英文块


def dec(addr, limit=64):
    i = addr - BASE
    out = []
    for _ in range(limit):
        b = IMG[i]
        if b == 0:
            return "".join(out)
        c = (b + 0x1E) & 0xFF
        out.append(chr(c) if 0x20 <= c < 0x7F else "?")
        i += 1
    return None


rows = []
a = SEG[0]
while a < SEG[1] - 2:
    t = dec(a)
    if t and 2 <= len(t) <= 24 and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '\-\./,:%&()]{1,}", t):
        rows.append((a, t))
        a += len(t.encode()) + 1
    else:
        a += 1
print("英文块可读串 %d 条" % len(rows))
n = 0
for a, t in rows:
    if len(t) <= 20:
        print("   0x%08X  %s" % (a, t))
        n += 1
        if n >= 190:
            break
