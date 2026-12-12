# -*- coding: utf-8 -*-
"""R02：draw_string 的列参数是否 1-based、负列会怎样、右端自适应公式。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import profiles
from unicorn.arm_const import UC_ARM_REG_PC
cpu, prof = profiles.build("P-cold")
target = cpu.ins + int(prof["ins"]); entry = profiles.RESET_ENTRY; guard = 0
while cpu.ins < target:
    guard += 1
    if guard > 64: break
    cpu._stop_reason = ""
    cpu.run(entry=entry, max_ins=target)
    entry = cpu.mu.reg_read(UC_ARM_REG_PC)
    if cpu._stop_reason in ("uc-error","strict-unknown-access","strict-noexec","max-instructions","guard","idle-wfi"):
        break
from k3ii.host.fwtext import FirmwareText
ft = FirmwareText(cpu, stride=384, size=0x80000)
W = 384

def span(buf, row=0, color=7):
    y = row * 48 + 24
    xs = [x for x in range(W) if buf[(y * W + x) * 4 + 3] != 0]
    return (xs[0], xs[-1]) if xs else None

print("== col 语义（用 8 字符）==")
for col in (-3, -2, -1, 0, 1, 2):
    buf = ft.draw("HHHHHHHH", col, 0, lines=1, color=7, bg=0, clear=True)
    print("   col=%d -> %s" % (col, span(buf)))

print("\n== 右端自适应：同一长度换列 ==")
for n, col in ((15, 0), (15, 1), (14, 1), (16, 0), (16, 1), (10, 12), (10, 13)):
    buf = ft.draw("H" * n, col, 0, lines=1, color=7, bg=0, clear=True)
    print("   len=%2d col=%2d -> %s  期望 min(24*(col+1), %d)" % (n, col, span(buf), W - 24 * n))

print("\n== 反显底色的水平范围（8 字符，bg 白）==")
buf = ft.draw("HHHHHHHH", 0, 0, lines=1, color=0, bg=7, clear=True)
y = 24 * W * 4
xs = [x for x in range(W) if buf[y + x * 4 + 3] != 0]
print("   非黑列 %r" % ((xs[0], xs[-1]) if xs else None,))
