# -*- coding: utf-8 -*-
"""真的截一张**模拟器窗口**（裁到窗口矩形），不是合成预览、也不是整屏。

先按标题找到窗口（EnumWindows + GetWindowRect），再 ImageGrab.grab(bbox) 裁图。
找不到就如实失败 —— 这张图不许伪造。整屏原图截完立刻删（含桌面隐私）。
"""
import ctypes, ctypes.wintypes as wt, os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "docs", "images", "k3ii-ui-window.png")
TITLE_HINT = "PENTAX K-3 II"

user32 = ctypes.windll.user32
EnumWindows = user32.EnumWindows
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

def find_window():
    found = []
    def cb(hwnd, lparam):
        n = user32.GetWindowTextLengthW(hwnd)
        if n:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if TITLE_HINT in buf.value and user32.IsWindowVisible(hwnd):
                rect = wt.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                found.append((buf.value, hwnd, (rect.left, rect.top, rect.right, rect.bottom)))
        return True
    EnumWindows(EnumWindowsProc(cb), 0)
    return found

proc = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "run_ui.py"), "--camera"],
                        cwd=ROOT, env=dict(os.environ, UC_IGNORE_REG_BREAK="1"),
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    win = None
    for _ in range(24):
        time.sleep(1.0)
        cands = find_window()
        if cands:
            win = cands[0]
            break
    if win is None:
        print("没找到窗口（可能还在启动）"); sys.exit(0)
    title, hwnd, (l, t, r, b) = win
    print("窗口：%r  rect=(%d,%d,%d,%d)  %dx%d" % (title, l, t, r, b, r - l, b - t))
    try:
        user32.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(1.5)
    from PIL import ImageGrab
    shot = ImageGrab.grab(bbox=(l, t, r, b))
    shot.save(OUT)
    print("已存 %s（%dx%d, %d 字节）" % (OUT, shot.size[0], shot.size[1], os.path.getsize(OUT)))
finally:
    try:
        proc.terminate(); proc.wait(timeout=10)
    except Exception:
        try: proc.kill()
        except Exception: pass
    print("进程退出：", proc.returncode)
