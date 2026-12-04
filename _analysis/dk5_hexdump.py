
"""dk5: 十六进制/ASCII 转储开关名区，看清布局（短名 2-3 字符）。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()

def dump(a, b):
    print("=== %08X..%08X ===" % (a, b))
    for p in range(a, b, 16):
        row = data[p-BASE:p-BASE+16]
        hexs = " ".join("%02X" % c for c in row)
        txt = "".join(chr(c) if 32 <= c < 127 else "." for c in row)
        print("%08X  %-47s  %s" % (p, hexs, txt))
    print()

dump(0x0285F030, 0x0285F0A0)
dump(0x0285F440, 0x0285F4A0)
dump(0x0285F840, 0x0285F8A0)
