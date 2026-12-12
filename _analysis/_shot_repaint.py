# -*- coding: utf-8 -*-
"""试一个猜想：左侧残影是**首次布局留下的陈旧像素**（后面没人重画那一列）。
强制整窗重绘（+1px 再回来）后重新截图，看残影还在不在。"""
import ctypes, ctypes.wintypes as wt, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "_shot_repaint.png")
u = ctypes.windll.user32
Proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
SWP = 0x0004 | 0x0010        # SWP_NOZORDER | SWP_NOACTIVATE

def find():
    got = []
    def cb(hwnd, lp):
        n = u.GetWindowTextLengthW(hwnd)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, b, n + 1)
            if "PENTAX K-3 II" in b.value and u.IsWindowVisible(hwnd):
                r = wt.RECT(); u.GetWindowRect(hwnd, ctypes.byref(r))
                got.append(((r.left, r.top, r.right, r.bottom), hwnd))
        return True
    u.EnumWindows(Proc(cb), 0)
    return got

p = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "run_ui.py"), "--fwmenu"],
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
        print("没窗口"); sys.exit(0)
    (l, t, r, b), hwnd = win
    w, h = r - l, b - t
    print("窗口 %dx%d @(%d,%d)" % (w, h, l, t))
    # 强制整窗重绘：先 +1，再回原尺寸
    u.SetWindowPos(hwnd, 0, l, t, w + 1, h + 1, SWP); time.sleep(0.5)
    u.SetWindowPos(hwnd, 0, l, t, w, h, SWP); time.sleep(0.8)
    from PIL import ImageGrab
    ImageGrab.grab(bbox=(l, t, r, b)).save(OUT)
    print("已存", OUT)
finally:
    try: p.terminate(); p.wait(timeout=10)
    except Exception:
        try: p.kill()
        except Exception: pass
