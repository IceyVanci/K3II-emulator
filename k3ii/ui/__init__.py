# -*- coding: utf-8 -*-
"""虚拟界面层（A 阶段）。

设计约束：
  * 只依赖标准库（tkinter / threading / queue），**不引第三方**；
  * `layout.py` 是纯函数，不 import tkinter，因此可以脱离 GUI 单测；
  * `session.py` 把「模拟器的唯一所有权」放进一个工作线程，UI 线程只投递命令；
    这是因为 Unicorn 的 `Uc` 不支持并发访问（同进程多线程会崩）。
"""

from .input import BIT_TABLE, InputBridge, decode_status
from .layout import fit_inside, format_status, grid_rects, integer_scale
from .screen import (KIND_IMAGE, KIND_TEXT, LABEL_FW_TEXT, FirmwareFrameSource,
                     FirmwareTextSource, ScreenSource, StatePanelSource, fw_text_page,
                     make_default_source, state_lines)
from .session import EmulatorSession, SessionError

__all__ = ["EmulatorSession", "SessionError", "InputBridge", "decode_status",
           "BIT_TABLE", "ScreenSource", "FirmwareFrameSource", "StatePanelSource",
           "make_default_source", "state_lines", "KIND_IMAGE", "KIND_TEXT",
           "fit_inside", "format_status", "grid_rects", "integer_scale",
           "FirmwareTextSource", "LABEL_FW_TEXT", "fw_text_page"]
