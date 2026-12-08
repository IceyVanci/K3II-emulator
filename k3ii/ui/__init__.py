# -*- coding: utf-8 -*-
"""虚拟界面层（A 阶段）。

设计约束：
  * 只依赖标准库（tkinter / threading / queue），**不引第三方**；
  * `layout.py` 是纯函数，不 import tkinter，因此可以脱离 GUI 单测；
  * `session.py` 把「模拟器的唯一所有权」放进一个工作线程，UI 线程只投递命令；
    这是因为 Unicorn 的 `Uc` 不支持并发访问（同进程多线程会崩）。
"""

from .layout import fit_inside, format_status, grid_rects, integer_scale
from .session import EmulatorSession, SessionError

__all__ = ["EmulatorSession", "SessionError", "fit_inside", "format_status",
           "grid_rects", "integer_scale"]
