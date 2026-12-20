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
t0=time.time()
s=EmulatorSession().start(); s.boot('checkpoint')
print('boot %.2fs' % (time.time()-t0))
b=InputBridge(s)
src=RealStatusSource(pathlib.Path('_analysis/refs/probe_tk_frame.png'))
app=TkApp(s,b,src,auto_capture=True,screen_box=(480,320),key_box=(640,132),key_order=REALSCREEN_KEY_ORDER,poll_ms=400,main_size=(1034,1293),ui_scale='auto',sim_workarea=None,auto_refresh_ms=1500)
def pump(sec):
    end=time.time()+sec
    while time.time()<end: app.root.update(); time.sleep(0.02)
def click(key):
    i={k:n for n,k in enumerate(app.key_order)}[key]
    x,y,w,h=app._key_rects[i]
    app.key_canvas.event_generate('<Button-1>', x=int(x+w/2), y=int(y+h/2))
def st(tag):
    m=app.screen._menu; print(tag, 'page', app.screen.page, 'layer', getattr(m,'layer',None), 'root', getattr(m,'root_index',None), 'sub', getattr(m,'sub_index',None), 'notice', repr(getattr(m,'notice','')[:70]), '| status', app._status_text[:80])
app.open_panel('float'); app.open_panel('body'); app.open_panel('controls')
pump(4.0); st('after startup + 3 panels + auto1500')
click('KEY90'); pump(1.0); st('after KEY90')
click('4WD'); pump(0.6); st('after 4WD #1')
click('4WD'); pump(0.6); st('after 4WD #2')
click('4WOK'); pump(0.8); st('after 4WOK')
click('4WD'); pump(0.6); st('after 4WD sub')
click('4WR'); pump(0.6); st('after 4WR')
print('jpeg_pixels', app.screen.host_params.value('jpeg_pixels'))
click('4WOK'); pump(0.6); st('after confirm')
app.close(); sys.stdout.flush(); os._exit(0)