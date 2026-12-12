# -*- coding: utf-8 -*-
"""R06 效果实测：帧缓存把「换选中项」的重画从整页降到 2 行。"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from k3ii.engine import snapshot as S
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
cpu, _ = S.restore(IMG, S.read(os.path.join(ROOT, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
from k3ii.host.fwtext import FirmwareText
from k3ii.ui import fwmenu as M
from k3ii.ui.frame_cache import PageFrameCache

ft = FirmwareText(cpu, stride=M.MENU_STRIDE, size=0x80000)
cache = PageFrameCache(M.MENU_STRIDE, palette=M.palette())
model = M.default_stack()

t0 = time.perf_counter()
rows = model.page(hint="TICK 0")
buf, drawn, cached = cache.render(ft, rows, page_key=model.path_text())
t_first = (time.perf_counter() - t0) * 1000
print("首帧（整页 6 行）      %7.1f ms  drawn=%d cached=%d" % (t_first, drawn, cached))

t0 = time.perf_counter()
model.move(1)
rows = model.page(hint="TICK 0")
buf2, drawn, cached = cache.render(ft, rows, page_key=model.path_text())
t_move = (time.perf_counter() - t0) * 1000
print("换选中项（应变 2 行）  %7.1f ms  drawn=%d cached=%d  加速 %.2fx"
      % (t_move, drawn, cached, t_first / max(1e-9, t_move)))

t0 = time.perf_counter()
rows = model.page(hint="TICK 0")
buf3, drawn, cached = cache.render(ft, rows, page_key=model.path_text())
t_same = (time.perf_counter() - t0) * 1000
print("状态没变（应 0 行）    %7.1f ms  drawn=%d cached=%d" % (t_same, drawn, cached))

# 正确性：缓存出来的像素必须与"整页重画"一致
fresh = PageFrameCache(M.MENU_STRIDE, palette=M.palette())
frows = model.page(hint="TICK 0")
fbuf, _, _ = fresh.render(ft, frows, page_key=model.path_text())
print("缓存帧 == 整页重画帧 : %s" % (buf3 == fbuf))
print("统计：%r" % (cache.stats(),))
