# -*- coding: utf-8 -*-
"""对照实验：--camera --no-capture（不贴整页大图）时左侧那三个字符还在不在。"""
import ctypes, ctypes.wintypes as wt, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "_shot_nocap.png")
user32 = ctypes.windll.user32
Proc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

def find():
    got = []
    def cb(hwnd, lp):
        n = user32.GetWindowTextLengthW(hwnd)
        if n:
            b = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, b, n + 1)
            if "PENTAX K-3 II" in b.value and user32.IsWindowVisible(hwnd):
                r = wt.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
                got.append((b.value, (r.left, r.top, r.right, r.bottom)))
        return True
    user32.EnumWindows(Proc(cb), 0)
    return got

args = sys.argv[1:] or ["--camera", "--no-capture"]
p = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "run_ui.py")] + args,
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
        print("没有窗口"); sys.exit(0)
    l, t, r, b = win[1]
    print("窗口 rect=(%d,%d,%d,%d) %dx%d" % (l, t, r, b, r - l, b - t))
    time.sleep(1.0)
    from PIL import ImageGrab
    ImageGrab.grab(bbox=(l, t, r, b)).save(OUT)
    print("已存", OUT)
finally:
    try: p.terminate(); p.wait(timeout=10)
    except Exception:
        try: p.kill()
        except Exception: pass
