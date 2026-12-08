
# -*- coding: utf-8 -*-
"""m15_r06_body_tk —— 机壳层接进窗口的冒烟（**不需要模拟器**：用假会话）+ PIL 预览图。

注意：PIL 只在这个 _analysis 临时脚本里用，仓库依赖仍然只有 unicorn。
"""
import os, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)

from k3ii.ui.app import TkApp, BODY_THEMES
from k3ii.ui.screen import StatePanelSource
from k3ii.ui.body import compose_parts, hit_parts, theme_names

# ---- 假会话（窗口只读状态，不需要真模拟器）----
class FakeMachine:
    def __init__(self): self.ins=111; self.timer_ticks=7; self._stop_reason="idle-wfi"; self.router=type("R",(),{"devices":[]})()
class FakeSession:
    boot_kind="cold"
    def machine(self): return FakeMachine()
    def state(self):
        return {"ins":111,"ticks":7,"stop":"idle-wfi","devices":0,"frames":0,"console":""}
    def call(self, fn, *a, **k): return fn(*a, **k)
class FakeBridge:
    dirty=False
    def ensure_clean(self): return {"recovered":False}
    def tap(self, name, mode=2): return {"name":name,"down_bit":0,"up_bit":1}

def pump(app, sec):
    t0=time.time()
    while time.time()-t0 < sec:
        app.root.update(); time.sleep(0.01)

app=TkApp(FakeSession(), FakeBridge(), StatePanelSource(FakeSession()),
          body_box=(640,210), body_theme="dark", auto_capture=False)
pump(app, 0.4)
n_items=len(app.body_canvas.find_all())
print("机壳画布图元 item 数：%d（part 数 %d）" % (n_items, len(app._body_parts)))
print("主题可选：", theme_names(), " 当前：", app.body_theme)
# 点一个可命中的部位（取卡口环中心）
part=[p for p in app._body_parts if p["id"]=="front.mount_ring"][0]
rx,ry,rw,rh=part["rect"]; cx,cy=rx+rw/2, ry+rh/2
app._on_body_click(type("E",(),{"x":cx,"y":cy})())
print("点卡口中心 (%.0f,%.0f) -> status=%r" % (cx,cy,app.status.cget("text")))
# 换主题
name=app.cycle_theme(); pump(app, 0.2)
print("换主题后：%s，item 数 %d（按 tag 清场，不叠加）" % (name, len(app.body_canvas.find_all())))
app.close()

# ---- PIL 预览（只是给人看，不进仓库依赖）----
try:
    from PIL import Image, ImageDraw
except Exception as exc:
    print("跳过 PIL 预览：%r" % (exc,)); raise SystemExit(0)

def preview(theme, path, scale=1):
    W,H=640,210
    parts=compose_parts((0,0,W,H), theme=theme)
    from k3ii.ui.body import theme_tokens
    tok=theme_tokens(theme)
    img=Image.new("RGB",(W,H), tok.get("canvas","#111111"))
    d=ImageDraw.Draw(img)
    for p in parts:
        fill=p.get("fill"); stroke=p.get("stroke")
        k=p["kind"]
        if k=="rect":
            x,y,w,h=p["rect"]; d.rectangle((x,y,x+w,y+h), fill=fill, outline=stroke)
        elif k=="roundrect":
            x,y,w,h=p["rect"]; r=max(1,int(p.get("radius") or 0))
            d.rounded_rectangle((x,y,x+w,y+h), radius=r, fill=fill, outline=stroke)
        elif k=="ellipse":
            x,y,w,h=p["rect"]; d.ellipse((x,y,x+w,y+h), fill=fill, outline=stroke)
        elif k=="polygon" and p.get("points"): d.polygon(p["points"], fill=fill)
        elif k=="line" and p.get("points"): d.line(p["points"], fill=p.get("stroke") or fill or "#888888")
        elif k=="text" and p.get("text"):
            x,y=p["points"][0]
            d.text((x,y), p["text"], fill=fill or "#cccccc", anchor="mm")
    img.save(path)
    print("已写 %s（%s 主题，%d 个图元）" % (path, theme, len(parts)))

preview("dark", os.path.join(HERE,"body_preview_dark.png"))
preview("studio", os.path.join(HERE,"body_preview_studio.png"))
