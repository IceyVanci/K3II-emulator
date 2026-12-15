# -*- coding: utf-8 -*-
"""E55：4 个 draw_string 薄封装的指令数重数（2026-12-15 23:5x 补课；只读镜像）。

背景：m22_layout_report §2.2 写 33/46/33/35（合计 147）——那是截断到 epilogue 前的旧数。
m25_draw_report §2.1 的区间（capstone）重数为 36/47/34/36 = 153；本脚本可复跑核对。
用法：& $PY _analysis\m42_e55_wrapper_recount.py
"""
import pathlib
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG = (ROOT / "_analysis" / "p0_image.bin").read_bytes()
BASE = 0x02000000
RANGES = [("W0", 0x025C9744, 0x025C97D4), ("W1", 0x0269F430, 0x0269F4EC),
          ("W2", 0x0283EDF4, 0x0283EE7C), ("W3", 0x02862880, 0x02862910)]
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
tot = 0
for name, a, b in RANGES:
    ins = list(md.disasm(IMG[a - BASE:b - BASE], a))
    tot += len(ins)
    print("%s %#010x..%#010x  n=%d  last=%#010x %s %s" % (
        name, a, b, len(ins), ins[-1].address, ins[-1].mnemonic, ins[-1].op_str))
print("TOTAL", tot)
assert [len(list(md.disasm(IMG[a - BASE:b - BASE], a))) for _, a, b in RANGES] == [36, 47, 34, 36]
assert tot == 153