# -*- coding: utf-8 -*-
"""soak 工具（_analysis/soak/soak_pytest.py）与账本的回归。

覆盖（2026-12-15 23:3x 补课）：
  * 续跑改写自身入库账本 `_analysis/soak/soak_result.json` 不算 source_dirty；
  * 真正的源码改动 / `_analysis/` 之外的未跟踪文件仍算 source_dirty；
  * 分类器：exit 0 + 汇总行 -> ok；NTSTATUS -> native_crash；timeout；
  * 账本 soak_result.json 自洽：schema、runs_completed、逐条 is_ok、summary；
  * 退出路径守卫（run_ui._close_session 的 os._exit + session 的 atexit 守卫）仍在。

全部是纯解析/静态断言：不起 pytest 子进程，不跑模拟器。
"""

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOAK_PY = ROOT / "_analysis" / "soak" / "soak_pytest.py"
LEDGER = ROOT / "_analysis" / "soak" / "soak_result.json"


def _load_soak():
    spec = importlib.util.spec_from_file_location("k3ii_soak_pytest", SOAK_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fake_git(monkeypatch, status_text, head="fa82e0f"):
    mod = _load_soak()

    def fake(args, timeout=20):
        if "rev-parse" in args:
            return 0, head + "\n", ""
        return 0, status_text, ""

    monkeypatch.setattr(mod, "_run_cmd", fake)
    return mod


def test_soak_git_snapshot_own_ledger_is_not_source_dirty(monkeypatch):
    mod = _fake_git(monkeypatch, " M _analysis/soak/soak_result.json\n")
    snap = mod.git_snapshot()
    assert snap["dirty"] is True
    assert snap["source_dirty"] is False
    assert snap["dirty_tracked"] == []
    assert snap["dirty_tracked_soak"] == ["M _analysis/soak/soak_result.json"]


def test_soak_git_snapshot_real_source_changes_stay_source_dirty(monkeypatch):
    mod = _fake_git(monkeypatch, " M k3ii/host/core2boot.py\n")
    snap = mod.git_snapshot()
    assert snap["source_dirty"] is True
    assert snap["dirty_tracked"] == ["M k3ii/host/core2boot.py"]
    assert snap["dirty_tracked_soak"] == []

    mod = _fake_git(monkeypatch, "?? stray_file.py\n")
    snap = mod.git_snapshot()
    assert snap["source_dirty"] is True
    assert snap["dirty_untracked_other"] == ["stray_file.py"]

    mod = _fake_git(monkeypatch, "?? _analysis/m42_semantics_audit.md\n")
    snap = mod.git_snapshot()
    assert snap["source_dirty"] is False
    assert snap["dirty_untracked_analysis"] == ["_analysis/m42_semantics_audit.md"]


def test_soak_classify_ok_crash_timeout():
    mod = _load_soak()
    ok = mod.classify_run(0, stdout_text=".... [100%]\n\n480 passed, 1 skipped in 372.50s (0:06:12)\n")
    assert ok["status"] == "ok" and ok["is_ok"] is True
    assert ok["tests_total"] == 481
    crash = mod.classify_run(-1073741819)
    assert crash["status"] == "native_crash" and crash["is_crash"] is True
    assert crash["ntstatus"] == "0xC0000005"
    assert mod.classify_run(0, timed_out=True)["status"] == "timeout"
    assert mod.classify_run(0, stdout_text="....\n")["status"] == "ok_no_summary"


def test_soak_ledger_is_self_consistent():
    # 注意：soak 运行期间账本 state=running，且账本可以如实记录历史 test_failure
    # （例如 2026-12-15 23:34 的 testbug 记录，见 _analysis/soak/ARCHIVE-2026-12-15-2328-testbug.md）。
    # 本用例只做「结构自洽」断言：不假定 finished，也不假定全绿。
    data = json.loads(LEDGER.read_text(encoding="utf-8"))
    assert data["schema"] == "soak-v1"
    runs = data["runs"]
    assert data["state"] in ("planned", "running", "finished", "interrupted")
    assert data["runs_completed"] == len(runs)
    assert [r["run"] for r in runs] == list(range(1, len(runs) + 1))
    allowed = ("ok", "test_failure", "native_crash", "timeout", "interrupted",
               "pytest_error", "abnormal_exit", "ok_no_summary")
    for r in runs:
        assert r["status"] in allowed
        assert r["is_ok"] == (r["status"] == "ok")
        assert r["duration_s"] > 0
    s = data["summary"]
    assert s["runs"] == len(runs)
    assert s["ok"] == sum(1 for r in runs if r["status"] == "ok")
    assert s["crashes"] == sum(1 for r in runs if r.get("is_crash"))
    assert s["failures"] == sum(1 for r in runs if r["status"] == "test_failure")
    assert len(s["tests"]["values"]) == sum(1 for r in runs if r.get("tests_total") is not None)


def test_exit_path_guards_still_wired():
    run_ui = (ROOT / "run_ui.py").read_text(encoding="utf-8")
    assert "def _close_session(session):" in run_ui
    assert "hard_exit_if_thread_alive(session)" in run_ui
    session = (ROOT / "k3ii" / "ui" / "session.py").read_text(encoding="utf-8")
    assert "@atexit.register" in session
    assert "thread_alive_after_close" in session
    assert "_LIVE.add(self)" in session
    assert "def hard_exit_if_thread_alive" in session
    assert "os._exit(0)" in session
    app = (ROOT / "k3ii" / "ui" / "app.py").read_text(encoding="utf-8")
    assert "hard_exit_if_thread_alive(self.session)" in app
