# -*- coding: utf-8 -*-
"""E46d：三个异常处理器各自的格式串（0x02027610 的第一个参数）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
def cstr(va, n=80):
    b = img[va - BASE: va - BASE + n]
    s = b.split(b"\x00")[0]
    return s.decode("latin-1")
for site, name in ((0x020B526C, "Reset 家族"), (0x020B5278, "SVC 家族"), (0x020B5284, "**PrefetchAbort 家族**")):
    # mov r1,r0 ; add r0, pc, #imm ; b ...
    import struct
    w = struct.unpack_from("<I", img, site - BASE + 8)[0]      # add r0, pc, #imm
    imm = w & 0xFF
    rot = ((w >> 8) & 0xF) * 2
    imm = ((imm >> rot) | (imm << (32 - rot))) & 0xFFFFFFFF if rot else imm
    target = site + 8 + 8 + imm    # ARM: pc = 该指令地址 + 8；+8 因为 add 在 site+8
    print("%-20s add@0x%08X imm=0x%X -> 串地址 0x%08X" % (name, site + 8, imm, target))
    print("    %r" % cstr(target, 96))
