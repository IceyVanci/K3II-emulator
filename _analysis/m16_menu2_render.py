
# -*- coding: utf-8 -*-
"""m16_menu2_render —— 直接渲染「根页 / 二级页」两张图（不需要 Tk）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from k3ii.host.fwtext import FirmwareText
from k3ii.ui.fwmenu import default_stack, render_page
from k3ii.ui.session import describe

cpu,_=profiles.build("P-resume")
ft=FirmwareText(cpu, stride=384, size=0x80000)
st=describe(cpu)
model=default_stack()
hint="TICK %s" % st.get("ticks")
buf,rows=render_page(ft, model, hint=hint)
ft.save_png(os.path.join(HERE,"frame_menu_root.png"), buf, lines=len(rows))
print("根页：path=%s depth=%d 行数=%d -> frame_menu_root.png" % (model.path_text(), model.depth, len(rows)))
ok=model.enter()
print("enter()=%s" % ok)
buf,rows=render_page(ft, model, hint=hint)
ft.save_png(os.path.join(HERE,"frame_menu_sub.png"), buf, lines=len(rows))
print("二级页：path=%s depth=%d 行数=%d 标题行=%r -> frame_menu_sub.png"
      % (model.path_text(), model.depth, len(rows), rows[0][0]))
