
# -*- coding: utf-8 -*-
"""m14_r05_menu —— R05：固件字库渲染的菜单页 + 按键改变选中项（交互回路）。"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from k3ii.ui.session import describe
from k3ii.ui.fwmenu import MenuModel, render_page, LABEL_MENU
from k3ii.host.fwtext import FirmwareText

cpu,_=profiles.build("P-resume")
ft=FirmwareText(cpu, stride=384, size=0x80000)
model=MenuModel()
st=describe(cpu)
r=render_page(ft, model, hint="TICK %s" % st.get("ticks"))
buf,rows=r
s=FirmwareText.stats(buf)
print("页行数=%d 缓冲=%d 字节 非零像素=%d 颜色种数=%d" % (len(rows), len(buf), s["nonzero"], len(s["colors"])))
print("颜色：", [(hex(k),v) for k,v in list(s["colors"].items())[:6]])
ft.save_png(os.path.join(HERE,"frame_fwmenu_0.png"), buf, lines=len(rows))
for i in range(2):
    model.move(1)
    buf,rows=render_page(ft, model, hint="TICK %s" % st.get("ticks"))
    ft.save_png(os.path.join(HERE,"frame_fwmenu_%d.png" % (i+1)), buf, lines=len(rows))
    print("选中=%d %-14s -> frame_fwmenu_%d.png" % (model.selected, model.choose(), i+1))
print("标签：", LABEL_MENU)
print("渲染调用总次数 =", ft.calls)
