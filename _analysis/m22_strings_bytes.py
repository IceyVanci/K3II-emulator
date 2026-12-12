# -*- coding: utf-8 -*-
"""解码器疑点取证：把几个"词首字母解码错误"的串的原始字节打出来。

已知症状（decode_ui.py 规则）：SAVE 3ETTINGS / TIME 3ETTING / DISPLAY /FF / FOCUS 0EAKING
假设：编码对「某些位置的字符」用了另一条分支。先用原始字节验证，不猜。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
for name, addr in (("SAVE SETTINGS?", 0x02E4BA42), ("SELECT A FOLDER", 0x02E4BAED),
                   ("TIME SETTING?", 0x02E4BB2A), ("DISPLAY OFF?", 0x02E4B964),
                   ("SHARPNESS", 0x02E4C369), ("MEMORY CARD FULL", 0x02E4B895)):
    off = addr - BASE
    raw = IMG[off:off + 24]
    txt = raw.split(b"\x00")[0]
    print("%-18s 0x%08X  %s" % (name, addr, " ".join("%02X" % b for b in txt)))
    # 两种还原：b+0x1E（词首/首字符规则）与 b-2（其余规则）
    print("   +1E -> %r" % "".join(chr((b + 0x1E) & 0xFF) if 0x20 <= ((b + 0x1E) & 0xFF) < 0x7F else "." for b in txt))
    print("   -2  -> %r" % "".join(chr(b - 2) if 0x20 <= b - 2 < 0x7F else "." for b in txt))
