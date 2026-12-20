# -*- coding: utf-8 -*-
"""E57（可选加固）：app.close() 与 run_ui._close_session 共用 E49 的硬退出兜底（2026-12-16）。

判据（exit_paths_audit.md §4）：
  * `hard_exit_if_thread_alive(session)`：thread_alive_after_close=True → flush + os._exit(0)；
    线程已停 → 返回 False、不退出；
  * `TkApp.close()` 在 session.close() 后调用同一 helper（WM_DELETE_WINDOW 也走 close）；
    线程停时照旧 root.destroy()；走兜底时不再 destroy；
  * run_ui._close_session 用同一 helper（静态断言）。
"""

import pathlib
import queue

from k3ii.ui import session as session_mod
from k3ii.ui.session import hard_exit_if_thread_alive


class FakeSession:
    def __init__(self, alive=False):
        self.thread_alive_after_close = alive
        self.close_calls = 0

    def close(self, timeout=5.0):
        self.close_calls += 1
        return None


class FakeRoot:
    def __init__(self):
        self.destroyed = 0

    def destroy(self):
        self.destroyed += 1


def _make_app(sess):
    # 不建 Tk 窗口：只走 TkApp.close 的代码路径（伪造 session / root / _jobs / _closed）
    from k3ii.ui.app import TkApp
    app = TkApp.__new__(TkApp)
    app.session = sess
    app.root = FakeRoot()
    app._jobs = queue.Queue()
    app._closed = False
    return app


def test_hard_exit_helper_does_nothing_when_thread_stopped():
    called = []
    assert hard_exit_if_thread_alive(FakeSession(False), _exit=called.append) is False
    assert called == []


def test_hard_exit_helper_exits_when_thread_alive():
    called = []
    assert hard_exit_if_thread_alive(FakeSession(True), _exit=called.append) is True
    assert called == [0]


def test_app_close_uses_shared_hard_exit_helper(monkeypatch):
    calls = []
    monkeypatch.setattr(session_mod, "hard_exit_if_thread_alive",
                        lambda s: calls.append(s) or True)
    sess = FakeSession(True)
    app = _make_app(sess)
    app.close()
    assert sess.close_calls == 1
    assert calls == [sess]
    assert app._closed is True
    assert app.root.destroyed == 0   # 走兜底：不 destroy（真实情况 os._exit(0) 已退出）


def test_app_close_normal_path_destroys_root(monkeypatch):
    calls = []
    monkeypatch.setattr(session_mod, "hard_exit_if_thread_alive",
                        lambda s: calls.append(s) or False)
    sess = FakeSession(False)
    app = _make_app(sess)
    app.close()
    assert calls == [sess]
    assert app.root.destroyed == 1
    app.close()   # 幂等：第二次直接 return
    assert sess.close_calls == 1


def test_run_ui_close_session_uses_shared_helper():
    src = (pathlib.Path(__file__).resolve().parents[1] / "run_ui.py").read_text(encoding="utf-8")
    assert "hard_exit_if_thread_alive(session)" in src
