# -*- coding: utf-8 -*-
"""R06 端到端：走真实的 FirmwareMenuSource 路径，确认第二帧只重画 2 行。"""
import os, sys, time, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from k3ii.engine import snapshot as S
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
cpu, _ = S.restore(IMG, S.read(os.path.join(ROOT, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)

from k3ii.ui.screen import FirmwareMenuSource

class Ses:
    boot_kind = "checkpoint"
    def __init__(self, m): self._m = m
    def machine(self): return self._m
    def call(self, fn, *a, **kw): return fn(*a, **kw)

src = FirmwareMenuSource(Ses(cpu), pathlib.Path(HERE) / "_auto_cache.png")
for i in range(3):
    t0 = time.perf_counter()
    r = src.capture()
    dt = (time.perf_counter() - t0) * 1000
    info = r["info"]
    print("帧 %d: %6.1f ms  drawn=%s cached=%s  render_ms=%s  choice=%r"
          % (i, dt, info.get("drawn_rows"), info.get("cached_rows"),
             info.get("render_ms"), info.get("choice")))
    if i == 1:
        src.handle_key("KEY91")
print("png:", src.png_path, os.path.getsize(src.png_path), "字节")
os.remove(str(src.png_path))
