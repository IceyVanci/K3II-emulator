# -*- coding: utf-8 -*-
"""显示上电 + 出帧的回归（k3ii/host/display_bringup.py）。

为什么需要检查点：显示任务要到 tick≈11238 才批量创建，全新启动 3.6M 条跑不到那一刻；
所以这组用例在缺检查点时整组跳过 —— 跳过不等于通过，README 里写明了如何生成检查点。
"""

import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
CKPT = ROOT / "_checkpoints" / "boot.k3s"

pytestmark = pytest.mark.skipif(
    not (IMAGE.exists() and CKPT.exists()),
    reason="需要 _analysis/p0_image.bin 与 _checkpoints/boot.k3s（两者都不进 git）",
)


@pytest.fixture(scope="module")
def booted():
    """从检查点续跑一小段，得到「显示任务已存在」的现场。"""
    from k3ii.engine import snapshot as S

    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(CKPT), mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.resume(cpu.ins + 200_000)
    return cpu


@pytest.fixture(scope="module")
def brought(booted):
    from k3ii.host.display_bringup import DisplayBringup

    probe = DisplayBringup(booted)
    return probe, probe.bring_up()


def test_reaches_display_task_pump(brought):
    _probe, res = brought
    assert res["ok"] is True, res.get("reason")


def test_firmware_api_steps_succeed(brought):
    _probe, res = brought
    steps = res["steps"]
    for name in ("init", "claim1", "setmode", "claim2", "upload"):
        assert steps[name] == 0, "%s 返回 %s" % (name, steps[name])
    # setlayers 可能不回到返回桩（内部会切上下文），成功与否以状态块为准
    assert steps.get("setlayers") in (0, None)


def test_state_flag_and_capacity(brought):
    _probe, res = brought
    state = res["state"]
    assert state[3] == 1, "state+0x0C 应为 1（setmode 第一参数）"
    assert res["capacity"] == (1280, 720), res["capacity"]


def test_frame_committed_to_dpu(brought):
    _probe, res = brought
    assert res["commits"] == 1
    assert res["frames"] == 1
    assert res["upload_writes"] > 0
    assert res["expand_writes"] > 0


def test_render_png_writes_file(brought, tmp_path):
    probe, res = brought
    assert res["frames"] == 1
    out = tmp_path / "bringup.png"
    w, h = probe.render_png(out, 0, scale=2)
    assert out.exists() and out.stat().st_size > 0
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert w > 0 and h > 0
