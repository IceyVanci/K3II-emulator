# -*- coding: utf-8 -*-
"""R06 优化探测：直调前的 uc.ctl_flush_tb() 现在还必要吗？

背景：2026-12-09 的 8 倍慢路径是因为「区间钩子」在机器跑过之后不再触发，
修法是直调前清 TB 缓存 + 改用**全指令钩子**。既然全指令钩子已经加上了，
清缓存可能已经多余 —— 每清一次，draw_string 那一段代码都要重新翻译（~200 ms/行）。

判据：不清缓存时 (a) 调用还能正常回到返桩；(b) 像素与清缓存时**逐字节相同**；(c) 更快。
"""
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

uc = cpu.mu

def paint(ft):
    model = M.default_stack()
    return M.render_page(ft, model, hint="TICK 0")

ft = FirmwareText(cpu, stride=M.MENU_STRIDE, size=0x80000)
t0 = time.perf_counter(); buf_flush, rows = paint(ft); t_flush = (time.perf_counter() - t0) * 1000

orig = uc.ctl_flush_tb

def noop():
    return None

uc.ctl_flush_tb = noop
try:
    t0 = time.perf_counter(); buf_noflush, _ = paint(ft); t_noflush = (time.perf_counter() - t0) * 1000
finally:
    uc.ctl_flush_tb = orig

print("清缓存  : %7.1f ms   像素非零 %d" % (t_flush, ft.stats(buf_flush)["nonzero"]))
print("不清缓存: %7.1f ms   像素非零 %d" % (t_noflush, ft.stats(buf_noflush)["nonzero"]))
print("像素逐字节相同: %s" % (buf_flush == buf_noflush))
print("行数 %d；加速比 %.2fx" % (len(rows), t_flush / max(1e-9, t_noflush)))
# 再跑一次确认可复现（不清缓存）
uc.ctl_flush_tb = noop
t0 = time.perf_counter(); buf2, _ = paint(ft); t2 = (time.perf_counter() - t0) * 1000
uc.ctl_flush_tb = orig
print("不清缓存（第二次）: %7.1f ms  像素一致 %s" % (t2, buf_flush == buf2))
