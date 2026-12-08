# -*- coding: utf-8 -*-
"""屏幕源（A4）：优先显示**固件自己上传的一帧**；拿不到就降级成「真实状态面板」。

三种结果的统一形状：
    {"kind": "image", "path": <png>, "size": (w, h), "info": {...}}
    {"kind": "text",  "lines": [str, ...],        "info": {...}}

设计原则（重要）：
  * **绝不伪造画面**。拿不到固件帧时给文字面板，并写明「固件尚未绘制」；
  * 抓帧动作发生在**会话线程**里（`session.call`），因为要碰 Cpu；
  * 探针对象要缓存：`DisplayBringup.__init__` 会装一个常驻的返回桩钩子，反复新建会累积钩子。
"""

import pathlib

from ..host.display_bringup import DisplayBringup
from .session import describe

KIND_IMAGE = "image"
KIND_TEXT = "text"

NOT_DRAWN = "固件尚未绘制（本窗口显示的是状态面板，不是固件画面）"


class ScreenSource:
    """屏幕源基类：`capture()` 返回统一形状的字典。"""

    kind = "base"

    def capture(self):
        raise NotImplementedError


def state_lines(state, note=NOT_DRAWN):
    """把状态字典排成若干行文字（纯函数，便于单测）。"""
    st = state or {}
    lines = [note, ""]
    for key, label in (("boot", "启动方式"), ("ins", "指令数"), ("ticks", "定时器 tick"),
                       ("stop", "停机原因"), ("devices", "设备数"), ("frames", "DPU 帧")):
        if key in st:
            lines.append("%-10s %s" % (label, st.get(key)))
    console = st.get("console") or ""
    if console:
        lines.append("%-10s %r" % ("控制台", console[:40]))
    return lines


class StatePanelSource(ScreenSource):
    """无检查点时的降级：显示真实状态，不显示假画面。"""

    kind = KIND_TEXT

    def __init__(self, session, note=NOT_DRAWN):
        self.session = session
        self.note = note

    def _worker(self):
        machine = self.session.machine()
        if machine is None:
            return {"kind": KIND_TEXT, "lines": [self.note, "", "会话尚未启动"], "info": {}}
        st = describe(machine)
        st["boot"] = self.session.boot_kind
        return {"kind": KIND_TEXT, "lines": state_lines(st, self.note), "info": st}

    def capture(self):
        return self.session.call(self._worker)


class FirmwareFrameSource(ScreenSource):
    """有检查点时：让固件自己上电并上传一帧，再把捕获结果画成 PNG。"""

    kind = KIND_IMAGE

    def __init__(self, session, png_path, probe_factory=None, scale=2):
        self.session = session
        self.png_path = pathlib.Path(png_path)
        self._probe_factory = probe_factory or (lambda machine: DisplayBringup(machine))
        self.scale = int(scale)
        self._probe = None
        self.captures = 0

    def _worker(self):
        machine = self.session.machine()
        if machine is None:
            return self._fallback(None, "会话尚未启动")
        if self._probe is None:
            self._probe = self._probe_factory(machine)
        res = self._probe.bring_up()
        if not res.get("ok") or not res.get("frames"):
            reason = res.get("reason") or "固件没有提交任何帧"
            return self._fallback(machine, reason, res)
        self.png_path.parent.mkdir(parents=True, exist_ok=True)
        w, h = self._probe.render_png(self.png_path, 0, scale=self.scale)
        self.captures += 1
        return {"kind": KIND_IMAGE, "path": str(self.png_path), "size": (w, h), "info": res}

    def _fallback(self, machine, reason, res=None):
        st = describe(machine) if machine is not None else {}
        st["boot"] = self.session.boot_kind
        note = "固件帧不可用：%s" % reason
        return {"kind": KIND_TEXT, "lines": state_lines(st, note),
                "info": res if res is not None else {}}

    def capture(self):
        return self.session.call(self._worker)


def make_default_source(session, png_path, have_checkpoint, probe_factory=None, scale=2):
    """有检查点走固件帧，没有就走状态面板（绝不伪造画面）。"""
    if have_checkpoint:
        return FirmwareFrameSource(session, png_path, probe_factory=probe_factory, scale=scale)
    return StatePanelSource(session)
