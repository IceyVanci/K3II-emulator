# -*- coding: utf-8 -*-
"""R4 界面级实测：FirmwareMenuSource.capture() 在"首访 / 换选中 / 进子页 / 回上级"各花多少 ms。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from k3ii.ui.session import EmulatorSession
from k3ii.ui.screen import FirmwareMenuSource
from k3ii.ui.fwmenu import default_stack

png = os.path.join(HERE, "_ui_glyph_measure.png")
ses = EmulatorSession().start()
try:
    ses.boot("checkpoint")
    src = FirmwareMenuSource(ses, png, model=default_stack())
    def cap(tag):
        r = src.capture().get("info") or {}
        print("  %-14s render=%7.1f ms  drawn_rows=%-2s cached=%-2s glyph(hit/miss)=%s/%s  choice=%r"
              % (tag, r.get("render_ms", -1), r.get("drawn_rows"), r.get("cached_rows"),
                 r.get("glyph_hits"), r.get("glyph_misses"), r.get("choice")))
        return r
    print("界面级 capture() 计时（P-resume 检查点，17 行菜单）：")
    cap("首访根页")
    cap("原页重画")
    src.handle_key("KEY91"); cap("换选中项")
    src.handle_key("S1"); cap("进子页(冷)")
    src.handle_key("S2"); cap("回上级(应命中)")
    src.handle_key("S1"); cap("再进子页(应命中)")
finally:
    ses.close()
    try: os.remove(png)
    except OSError: pass
