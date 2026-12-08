#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""run_ui：打开虚拟界面窗口（A 阶段的交付入口）。

用法（必须用内置 Python，系统 Python 3.13 已损坏）：
    python run_ui.py                 # 有检查点就用检查点（能抓固件帧）
    python run_ui.py --cold          # 强制冷启动（只有状态面板）
    python run_ui.py --no-capture    # 启动时不自动抓帧

窗口内容：
  * 屏幕画布：优先显示**固件自己上传的一帧**；拿不到就退到状态面板（并写明「固件尚未绘制」）；
  * 按键区：AF / S1 / S2 / KEY8F / KEY90 / KEY91，点击会走固件自己的折叠代码；
  * 状态栏：指令数 / tick / 停机原因 / 帧数 / 按键脏标记。

注意：按键折叠会让调度器停摆（已记录），所以抓帧前会自动用检查点恢复一次（约 1.4 s）。
"""

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
CHECKPOINT = ROOT / "_checkpoints" / "boot.k3s"
PNG = ROOT / "_analysis" / "frame_ui.png"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_ui")
    ap.add_argument("--cold", action="store_true", help="强制冷启动（不看检查点）")
    ap.add_argument("--no-capture", action="store_true", help="启动时不自动抓帧")
    ap.add_argument("--screen-scale", type=int, default=2, help="抓帧渲染倍率（默认 2）")
    args = ap.parse_args(argv)

    if not IMAGE.exists():
        print("缺少镜像 %s" % IMAGE)
        print("提示：镜像不进 git，需自行放回该路径。")
        return 2

    from k3ii.ui.app import TkApp
    from k3ii.ui.input import InputBridge
    from k3ii.ui.screen import make_default_source
    from k3ii.ui.session import EmulatorSession, SessionError

    have_ckpt = CHECKPOINT.exists() and not args.cold
    session = EmulatorSession().start()
    try:
        session.boot("checkpoint" if have_ckpt else "cold")
    except SessionError as exc:
        print("启动失败：%s" % exc)
        session.close()
        return 3

    bridge = InputBridge(session)
    screen = make_default_source(session, PNG, have_checkpoint=have_ckpt,
                                scale=int(args.screen_scale))
    app = TkApp(session, bridge, screen, auto_capture=not args.no_capture)
    print("已打开虚拟界面（%s）；关闭窗口即退出。"
          % ("检查点模式" if have_ckpt else "冷启动模式：只能看状态面板"))
    try:
        app.run()
    finally:
        app.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
