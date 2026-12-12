# -*- coding: utf-8 -*-
"""在英文块里按精确文本查地址（用于选页面标题/条目）。"""
import os, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
SEG = (0x02E38F53, 0x02E50217)

def dec(addr):
    i = addr - BASE; out = []
    while True:
        b = IMG[i]
        if b == 0: return "".join(out)
        c = (b + 0x1E) & 0xFF
        out.append(chr(c) if 0x20 <= c < 0x7F else "?")
        i += 1

rows = {}
a = SEG[0]
while a < SEG[1] - 2:
    t = dec(a)
    if 2 <= len(t) <= 24 and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 '\-\./,:%&()]{1,}", t):
        rows.setdefault(t, []).append(a); a += len(t) + 1
    else:
        a += 1
want = ["Display", "Contrast", "Brightness", "Sharpness", "Saturation", "Language", "Playback",
        "Movie", "Set-up", "Setup", "Menu", "Camera", "Image", "Quality", "Record", "Play",
        "Date Format", "World Time", "Text Size", "Composite Mode", "Parameter Adj.",
        "Initial Setting", "Status Screen", "Number of Shots", "Save Process", "Additive",
        "Average", "Bright", "Standard", "Large", "Medium", "Low", "High", "Manual",
        "Type1", "Type2", "Type3", "Auto", "On", "Off", "OK", "Cancel", "Enter", "Check",
        "Exit", "Delete", "Start", "Stop", "Adjust", "Details", "Destination", "Hometown",
        "DST", "yy/mm/dd", "mm/dd/yy", "dd/mm/yy", "Flash On", "Red-eye", "Slow-speed Sync",
        "Mirror Lock-up", "Multi-exposure", "Remote Ctrl", "Self-timer", "Interval"]
print("精确命中：")
for w in want:
    got = rows.get(w)
    print("   %-18s %s" % (w, ("0x%08X" % got[0]) if got else "—"))
