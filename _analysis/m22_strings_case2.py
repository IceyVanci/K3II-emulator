# -*- coding: utf-8 -*-
"""R01 探针 3：大小写字形到底是不是同一套（静态字形字节 + 渲染像素逐字节比较）。"""
import os, struct, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
OFFTAB = 0x029E1170
GBASE = 0x029E1314


def off_of(ch):
    return struct.unpack_from("<I", IMG, OFFTAB + (ch - 0x20) * 4 - BASE)[0]


print("== 静态字形字节 ==")
for ch in (0x41, 0x61, 0x53, 0x73):
    o = off_of(ch)
    raw = IMG[GBASE + o - BASE: GBASE + o - BASE + 16]
    print("   %r off=0x%04X  %s" % (chr(ch), o, " ".join("%02X" % b for b in raw)))

print("\n== 动态像素比较 ==")
import profiles
cpu, prof = profiles.build("P-cold")
from unicorn.arm_const import UC_ARM_REG_PC
target = cpu.ins + int(prof["ins"]); entry = profiles.RESET_ENTRY; guard = 0
while cpu.ins < target:
    guard += 1
    if guard > 64:
        break
    cpu._stop_reason = ""
    cpu.run(entry=entry, max_ins=target)
    entry = cpu.mu.reg_read(UC_ARM_REG_PC)
    if cpu._stop_reason in ("uc-error", "strict-unknown-access", "strict-noexec",
                            "max-instructions", "guard", "idle-wfi"):
        break
from k3ii.host.fwtext import FirmwareText, WHITE, BLACK
ft = FirmwareText(cpu)
bufs = {}
for text in ("A", "a", "Sharpness", "SHARPNESS"):
    bufs[text] = ft.draw(text, col=0, line=0, lines=1, color=WHITE, bg=BLACK)
for a, b in (("A", "a"), ("Sharpness", "SHARPNESS")):
    same = bufs[a] == bufs[b]
    diff = sum(1 for i in range(0, len(bufs[a]), 4) if bufs[a][i:i+4] != bufs[b][i:i+4])
    print("   %-12r vs %-12r 逐字节相同=%s  不同像素=%d" % (a, b, same, diff))
# 存一张对照 PNG：上排 Sharpness，下排 SHARPNESS
from k3ii.host.fwtext import _png, CELL_H
stride = ft.stride
rows = []
for text in ("Sharpness", "SHARPNESS"):
    b = bufs[text]
    rows.append(ft.to_rgb(b, stride, 1))
rows.append(ft.to_rgb(b"\x00" * (stride * CELL_H * 4), stride, 1))
_png(os.path.join(HERE, "m22_case_compare.png"), stride, CELL_H * 3,
     [r for grp in rows for r in grp])
print("   已存 _analysis/m22_case_compare.png")
