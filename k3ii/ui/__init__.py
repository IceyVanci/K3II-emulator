# -*- coding: utf-8 -*-
"""虚拟界面层（A 阶段）。

设计约束：
  * 只依赖标准库（tkinter / threading / queue），**不引第三方**；
  * `layout.py` / `viewport.py` 是纯函数，不 import tkinter，因此可以脱离 GUI 单测；
  * `session.py` 把「模拟器的唯一所有权」放进一个工作线程，UI 线程只投递命令；
    这是因为 Unicorn 的 `Uc` 不支持并发访问（同进程多线程会崩）。

v35.0 Phase C1（reviewer-v35-c1 M2）：改为 PEP 562 惰性导出——`from k3ii.ui.viewport import ...`
（例如 `run_ui.py --ui-info`）不再在包初始化时连带加载 session/input/screen/unicorn；
显式 `from k3ii.ui import EmulatorSession` 等仍按旧接口按需加载并缓存到模块全局。
"""

from importlib import import_module

_LAZY_EXPORTS = {
    "BIT_TABLE": (".input", "BIT_TABLE"),
    "InputBridge": (".input", "InputBridge"),
    "decode_status": (".input", "decode_status"),
    "fit_inside": (".layout", "fit_inside"),
    "format_status": (".layout", "format_status"),
    "grid_rects": (".layout", "grid_rects"),
    "integer_scale": (".layout", "integer_scale"),
    "KIND_IMAGE": (".screen", "KIND_IMAGE"),
    "KIND_TEXT": (".screen", "KIND_TEXT"),
    "LABEL_FW_TEXT": (".screen", "LABEL_FW_TEXT"),
    "FirmwareFrameSource": (".screen", "FirmwareFrameSource"),
    "FirmwareTextSource": (".screen", "FirmwareTextSource"),
    "ScreenSource": (".screen", "ScreenSource"),
    "StatePanelSource": (".screen", "StatePanelSource"),
    "fw_text_page": (".screen", "fw_text_page"),
    "make_default_source": (".screen", "make_default_source"),
    "state_lines": (".screen", "state_lines"),
    "EmulatorSession": (".session", "EmulatorSession"),
    "SessionError": (".session", "SessionError"),
}

__all__ = ["EmulatorSession", "SessionError", "InputBridge", "decode_status",
           "BIT_TABLE", "ScreenSource", "FirmwareFrameSource", "StatePanelSource",
           "make_default_source", "state_lines", "KIND_IMAGE", "KIND_TEXT",
           "fit_inside", "format_status", "grid_rects", "integer_scale",
           "FirmwareTextSource", "LABEL_FW_TEXT", "fw_text_page"]


def __getattr__(name):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError("module %r has no attribute %r" % (__name__, name))
    module_name, attr = target
    value = getattr(import_module(module_name, __name__), attr)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_LAZY_EXPORTS))
