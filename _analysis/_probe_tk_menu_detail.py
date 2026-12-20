# -*- coding: utf-8 -*-
import sys, time, pathlib, os
try: sys.stdout.reconfigure(line_buffering=True)
except Exception: pass
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from k3ii.ui.session import EmulatorSession
from k3ii.ui.input import InputBridge
from k3ii.ui.realscreen import RealStatusSource
from k3ii.ui.app import TkApp
from k3ii.ui.keylabels import REALSCREEN_KEY_ORDER
s=EmulatorSession().start(); s.boot('checkpoint')
b=InputBridge(s)
src=RealStatusSource(pathlib.Path('_analysis/refs/probe_tk_frame2.png'))
app=TkApp(s,b,src,auto_capture=True,screen_box=(480,320),key_box=(640,132),key_order=REALSCREEN_KEY_ORDER,poll_ms=400,main_size=(1034,1293),ui_scale='auto')
def pump(sec):
    end=time.time()+sec
    while time.time()<end: app.root.update(); time.sleep(0.02)
def click(key, w=0.5):
    i={k:n for n,k in enumerate(app.key_order)}[key]
    x,y,ww,hh=app._key_rects[i]
    app.key_canvas.event_generate('<Button-1>', x=int(x+ww/2), y=int(y+hh/2)); pump(w)
def st(tag):
    m=app.screen._menu; print(tag, '| page', app.screen.page, 'layer', m.layer, 'tab', m.tab_code, 'root', m.root_index, 'sub', m.sub_index, 'det', m.detail_item_id, 'notice', repr(m.notice[:60]))
pump(4.0); click('KEY90',0.8); st('menu A1')
for i in range(5): click('4WD',0.25)
st('after 4WDx5'); click('4WOK',0.8); st('after 4WOK on HDR Capture')
click('KEY90',0.5); st('after MENU back to root')
click('4WR',0.4); st('after 4WR to A2'); click('4WOK',0.8); st('A2 4WOK Lens Correction')
click('KEY90',0.5); click('4WL',0.4); st('back A1 after 4WL')
click('4WL',0.4); st('after 4WL to E4?')
print('menu_tab now', app.screen._menu.tab_code, 'root', app.screen._menu.root_index)
click('KEY90',0.5); print('page after exit', app.screen.page)
click('PLAY',0.5); print('page after PLAY', app.screen.page)
click('KEY90',0.6); st('menu after PLAY'); click('4WOK',0.8); st('B1 Slideshow detail')
app.close(); sys.stdout.flush(); os._exit(0)