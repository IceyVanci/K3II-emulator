# -*- coding: utf-8 -*-
# M13-A5：TkApp 冒烟（不进入 mainloop，手动泵事件，验证构建与异步抓帧/按键）
import sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from k3ii.ui.app import TkApp, KEY_ORDER
from k3ii.ui.input import InputBridge
from k3ii.ui.screen import make_default_source
from k3ii.ui.session import EmulatorSession
s = EmulatorSession().start()
s.boot('checkpoint')
bridge = InputBridge(s)
screen = make_default_source(s, '_analysis/frame_ui.png', have_checkpoint=True, scale=2)
app = TkApp(s, bridge, screen, auto_capture=False)
print('窗口标题: %s' % app.root.title())
print('按键矩形数: %d  屏幕画布: %sx%s' % (len(app._key_rects), app.screen_box[0], app.screen_box[1]))
def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.root.update()
        time.sleep(0.02)
pump(0.5)
print('轮询状态栏: %s' % app._status_text)
t0 = time.time(); app.capture(); pump(6)
print('抓帧后状态栏: %s（%.1f s）' % (app._status_text, time.time()-t0))
print('屏幕画布 item 数: %d  图片已加载: %s' % (len(app.screen_canvas.find_all()), app._photo is not None))
x, y, w, h = app._key_rects[KEY_ORDER.index('KEY91')]
class Ev: pass
ev = Ev(); ev.x = x + w // 2; ev.y = y + h // 2
app._on_key_click(ev); pump(1.5)
print('按键后状态栏: %s' % app._status_text)
print('dirty=%s' % bridge.dirty)
app.close()
print('已关闭')
