# -*- coding: utf-8 -*-
"""诊断：标题行到底被画到哪（逐列统计非零像素），并打印真实面包屑。"""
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
from k3ii.ui import fwmenu as M
ft = FirmwareText(cpu, stride=M.MENU_STRIDE, size=0x80000)

def cols(buf, stride, row):
    y = row * 48 + 24
    xs = [x for x in range(stride) if buf[(y * stride + x) * 4:(y * stride + x) * 4 + 4] != b"\x00\x00\x00\x00"]
    return (xs[0], xs[-1]) if xs else None

for text in ("AB", "ABCDEFGH", ".. > Date Format", ".. > World Time", "ABCDEFGHIJKLMNOP"):
    buf = ft.draw(text, 0, 0, lines=1, color=7, bg=0, clear=True)
    print("  %-20r len=%2d  非零列范围 %s" % (text, len(text), cols(buf, M.MENU_STRIDE, 0)))

stack = M.default_stack(); stack.enter()
print("breadcrumb=%r path_text=%r" % (stack.breadcrumb(), stack.path_text()))
buf, rows = M.render_page(ft, stack, hint="TICK 0")
print("row0=%r 非零列 %s" % (rows[0][0], cols(buf, M.MENU_STRIDE, 0)))
