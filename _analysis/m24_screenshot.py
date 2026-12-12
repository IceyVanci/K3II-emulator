# -*- coding: utf-8 -*-
"""尝试**真的**截一张模拟器窗口的图（不是合成预览）。

做法：后台起 run_ui.py --camera，等窗口出现，用 PIL.ImageGrab 抓全屏，裁到窗口范围（若拿得到句柄），
然后立刻终止进程。抓不到（无桌面会话/无 Tk）就如实报错——这张图不该伪造。
"""
import os, subprocess, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "docs", "images", "k3ii-ui-screenshot.png")

PY = sys.executable
cmd = [PY, "-u", os.path.join(ROOT, "run_ui.py"), "--camera"]
env = dict(os.environ, UC_IGNORE_REG_BREAK="1")
print("启动：", " ".join(cmd))
proc = subprocess.Popen(cmd, cwd=ROOT, env=env,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
try:
    time.sleep(12)          # 冷启动 + 建窗口
    if proc.poll() is not None:
        out = proc.stdout.read().decode("utf-8", "replace")[-2000:]
        print("进程提前退出（exit=%s）：\n%s" % (proc.returncode, out))
        sys.exit(0)
    from PIL import ImageGrab
    img = ImageGrab.grab()
    print("抓到屏幕 %dx%d" % img.size)
    img.save(OUT)
    print("已存", OUT, os.path.getsize(OUT), "字节（全屏；窗口在其中）")
finally:
    try:
        proc.terminate(); proc.wait(timeout=10)
    except Exception as exc:
        print("终止进程时：%r" % (exc,))
        try: proc.kill()
        except Exception: pass
    print("进程已退出：", proc.returncode)
