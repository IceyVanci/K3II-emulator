# -*- coding: utf-8 -*-
"""R01 出图：五页固件原文菜单（stride=384，即 16 字符格）。"""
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
    if guard > 64:
        break
    cpu._stop_reason = ""
    cpu.run(entry=entry, max_ins=target)
    entry = cpu.mu.reg_read(UC_ARM_REG_PC)
    if cpu._stop_reason in ("uc-error", "strict-unknown-access", "strict-noexec",
                            "max-instructions", "guard", "idle-wfi"):
        break
print("跑到 %d 条 / %s" % (cpu.ins, cpu._stop_reason))

from k3ii.host.fwtext import FirmwareText, CELL_H
from k3ii.ui import fwmenu as M

ft = FirmwareText(cpu, stride=M.MENU_STRIDE, size=0x80000)
pages = []
stack = M.default_stack()
buf, rows = M.render_page(ft, stack, hint="TICK 0")
pages.append(("ROOT %s" % stack.title, buf, rows))
for i in range(len(M.DEFAULT_ITEMS)):
    stack = M.default_stack()
    for _ in range(i):
        stack.move(1)
    stack.enter()
    buf, rows = M.render_page(ft, stack, hint="TICK 0")
    pages.append((stack.path_text(), buf, rows))
    print("  %-28s %d 行  %r" % (stack.path_text(), len(rows), [r[0] for r in rows]))

# 每页单独 PNG + 一张纵向拼接图
stride = ft.stride
allrows = []
for name, buf, rows in pages:
    ft.save_png(os.path.join(HERE, "m22_r01_%s.png" % name.split(" > ")[-1].replace(" ", "_").lower()),
                buf, lines=len(rows))
    allrows.extend(ft.to_rgb(buf, stride, len(rows)))
    allrows.extend([b"\x80" * (stride * 3)] * 6)   # 页间分隔条
from k3ii.host.fwtext import _png
_png(os.path.join(HERE, "m22_r01_all_pages.png"), stride, len(allrows), allrows)
print("拼接图：_analysis/m22_r01_all_pages.png  (%dx%d)" % (stride, len(allrows)))
