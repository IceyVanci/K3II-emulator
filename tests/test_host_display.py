# -*- coding: utf-8 -*-
"""host 侧显示探针的验收：固件自己的上传函数能被零补丁驱动，并落到 DPU 上。

这些测试的意义：把「显示链路（驱动 → 显示控制器）是通的」这件事钉住。
它**不**证明真机会显示什么（窗口语义未定），也**不**证明自然路径能出帧
（帧生产者仍在缺失项总表的 D 条目里）。
"""

import hashlib
import pathlib

import pytest

from k3ii.engine.cpu import Cpu
from k3ii.host.display import DisplayProbe, SCRATCH_BASE

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"


pytestmark = pytest.mark.skipif(not IMAGE.exists(),
                                reason="缺少 _analysis/p0_image.bin（镜像不进 git）")


@pytest.fixture(scope="module")
def booted():
    """整模块共用一个启动现场：启动很贵（3.5M 条），探针本身很便宜。"""
    cpu = Cpu(IMAGE.read_bytes(), mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    return cpu


@pytest.fixture(scope="module")
def probe(booted):
    return DisplayProbe(booted)


def test_probe_finds_dpu(probe):
    assert probe.dpu is not None
    assert probe.dpu.base == 0x20800000


def test_push_reaches_upload_function_and_returns(probe):
    r = probe.push(4, 2)
    assert r["returned"] is True, "没回到返回桩：直调掉进了异常/内核门"
    assert r["instructions"] > 0
    assert r["instructions"] < 200_000, "跑飞了才会用满指令预算"


def test_commit_value_is_m_shift8_or_n(probe):
    probe.push(4, 2)
    f = probe.dpu.frames[-1]
    assert f["value"] == 0x0204, "提交值应为 (M<<8)|N = (2<<8)|4"
    assert f["n"] == 4 and f["m"] == 2


def test_frame_captures_layer_writes(probe):
    probe.dpu.finalize()
    assert len(probe.dpu.frames) >= 1
    cnt = probe.dpu.window_counts(0)
    assert sum(cnt.values()) > 0, "帧里没有任何上传写"
    assert probe.dpu.expand_writes > 0, "字节展开窗口 0x20820000 没被写"


def test_two_pushes_open_two_frames(probe):
    before = probe.dpu.commits
    probe.push(4, 2)
    probe.push(8, 3)
    probe.dpu.finalize()
    assert probe.dpu.commits >= before + 2
    assert probe.dpu.frames[-1]["value"] == ((3 << 8) | 8)


def test_render_png_writes_readable_file(probe, tmp_path):
    probe.push(4, 2)
    probe.dpu.finalize()
    out = tmp_path / "frame.png"
    w, h = probe.render_png(out, 0, scale=2)
    assert out.exists() and out.stat().st_size > 0
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert w > 0 and h > 0


def test_scratch_page_is_emulator_owned():
    """临时页不在固件镜像里，也不在板级设备表里 —— 它只属于模拟器。"""
    assert SCRATCH_BASE == 0x0F000000
    img = IMAGE.read_bytes()
    assert len(img) < SCRATCH_BASE, "镜像不该覆盖模拟器临时页"


def test_firmware_image_bytes_never_change(probe):
    h0 = hashlib.sha256(IMAGE.read_bytes()).hexdigest()
    probe.push(4, 2)
    h1 = hashlib.sha256(IMAGE.read_bytes()).hexdigest()
    assert h0 == h1, "零补丁约束被破坏：镜像文件被改了"
