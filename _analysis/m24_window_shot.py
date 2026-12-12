# -*- coding: utf-8 -*-
"""真的截一张**模拟器窗口客户区**（不含窗口边框/阴影/桌面）。

修正（2026-12-13）：上一版用 GetWindowRect，它把窗口边框和阴影也算进去了，
于是截图左右边缘混进了**桌面上的文字** —— 我一开始误以为是 UI 绘制残留。
本版改用 GetClientRect + ClientToScreen，只截客户区。
"""
import ctypes, ctypes.wintypes as wt, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "docs", "images", "k3ii-ui-window.png")
u = ctypes.windll.user32
Proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

def find():
    got = []
    def cb(hwnd, lp):
        n = u.GetWindowTextLengthW(hwnd)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, b, n + 1)
            if "PENTAX K-3 II" in b.value and u.IsWindowVisible(hwnd):
                got.append((b.value, hwnd))
        return True
    u.EnumWindows(Proc(cb), 0)
    return got

def client_box(hwnd):
    rc = wt.RECT()
    u.GetClientRect(hwnd, ctypes.byref(rc))
    origin = wt.POINT(0, 0)
    u.ClientToScreen(hwnd, ctypes.byref(origin))
    return (origin.x, origin.y, origin.x + rc.right, origin.y + rc.bottom)

p = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "run_ui.py"), "--camera"],
                     cwd=ROOT, env=dict(os.environ, UC_IGNORE_REG_BREAK="1"),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    win = None
    for _ in range(24):
        time.sleep(1.0)
        c = find()
        if c:
            win = c[0]; break
    if not win:
        print("没找到窗口"); sys.exit(0)
    title, hwnd = win
    try:
        u.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(1.5)
    box = client_box(hwnd)
    print("窗口 %r 客户区 (%d,%d)-(%d,%d)  %dx%d"
          % (title, box[0], box[1], box[2], box[3], box[2] - box[0], box[3] - box[1]))
    from PIL import ImageGrab
    shot = ImageGrab.grab(bbox=box)
    shot.save(OUT)
    print("已存 %s（%dx%d，%d 字节）" % (OUT, shot.size[0], shot.size[1], os.path.getsize(OUT)))
finally:
    try: p.terminate(); p.wait(timeout=10)
    except Exception:
        try: p.kill()
        except Exception: pass
