
"""诊断命令的冒烟测试。

为什么值得测：这两个命令是后续所有分析的入口，一旦它们因为板级改动而崩，
排查会从「看输出」退化成「先修工具」。所以至少要保证：
  * 能在检查点上正常跑完（退出码 0）；
  * 输出里包含关键的阶段标题（防止静默返回空）。
"""

import pathlib

import pytest

from k3ii.cli import display, hoststate

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"


@pytest.fixture(scope="module", autouse=True)
def _need_artifacts():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")


def test_hoststate_runs_and_reports_task_table(capsys):
    assert hoststate.main(["--top", "3"]) == 0
    out = capsys.readouterr().out
    assert "内核对象表" in out
    assert "任务槽" in out
    assert "状态分布" in out


def test_hoststate_raw_mode_runs(capsys):
    """--raw 从复位跑，不依赖检查点，用来验证「没有检查点也能用」。"""
    assert hoststate.main(["--raw", "--ins", "3_600_000".replace("_", "")]) == 0
    out = capsys.readouterr().out
    assert "stop=" in out


def test_display_reports_all_four_stages(capsys):
    assert display.main([]) == 0
    out = capsys.readouterr().out
    for marker in ("环节 1", "环节 2", "环节 3", "环节 4", "结论"):
        assert marker in out, "缺少阶段标记: %s" % marker
    assert "0x4041E878" in out
    assert "61d545edaeea42a8" in out or "SHA256" in out


def _repo_tmp() -> pathlib.Path:
    """仓库内受控临时目录。

    2026-12-04：外部审计在本环境遇到 test_display_png_export 的 tmp_path 报 WinError 5
    （系统临时目录不可写/不可扫描）。tests/test_snapshot.py 早就因为同样原因不用 tmp_path，
    这里统一成同一做法，避免"换台机器就红"。
    """
    d = pathlib.Path(__file__).resolve().parents[1] / "_checkpoints" / "_pytest_tmp"
    d.mkdir(parents=True, exist_ok=True)
    return d


def test_display_png_export(capsys):
    out_png = _repo_tmp() / "fb.png"
    assert display.main(["--png", str(out_png)]) == 0
    assert out_png.exists()
    head = out_png.read_bytes()[:8]
    assert head == b"\x89PNG\r\n\x1a\n"
