# -*- coding: utf-8 -*-
"""R02 判定：那 24 px 到底是「列 1 基」还是「字形自带左留白」？
判据：找一个墨迹贴左边缘的字形（_ / | / 1 / W），看 col=0 时墨迹起点是不是 0。"""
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
W = 384
ft = FirmwareText(cpu, stride=W, size=0x80000)

def inks(buf, row=0):
    y = row * 48 + 24
    xs = [x for x in range(W) if buf[(y * W + x) * 4 + 3] != 0]
    return (xs[0], xs[-1]) if xs else None

print("== 单字墨迹（col=0）==")
for ch in "_|1WHA. @":
    if ch == " ":
        continue
    buf = ft.draw(ch, 0, 0, lines=1, color=7, bg=0, clear=True)
    print("   %r -> %s" % (ch, inks(buf)))

print("\n== 16 字符：逐行看墨迹（判断换行/裁剪/位移）==")
buf = ft.draw("ABCDEFGHIJKLMNOP", 0, 0, lines=2, color=7, bg=0, clear=True)
for row in (0, 1):
    print("   row%d %s" % (row, inks(buf, row)))

print("\n== 15 字符 col=0 / col=1 ==")
for col in (0, 1):
    buf = ft.draw("ABCDEFGHIJKLMNO", col, 0, lines=1, color=7, bg=0, clear=True)
    print("   col=%d %s" % (col, inks(buf)))
