# -*- coding: utf-8 -*-
"""第二核「按固件协议启动」的回归（k3ii/host/core2boot.py）。

判据（2026-12-13 实测）：从复位向量 0x02000200 起跑、把 A9 的交班字投进去之后，
第二核必须走完 9 个里程碑、并把 16 KiB 从 0x020CC000 拷到 0x40000000（逐字节相等）。
"""

import pathlib

import pytest

from k3ii.host import core2boot

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = ROOT / "_analysis" / "p0_image.bin"

need_machine = pytest.mark.skipif(not IMAGE.exists(),
                                  reason="缺少 _analysis/p0_image.bin（镜像不进 git）")


@pytest.fixture(scope="module")
def result():
    if not IMAGE.exists():
        pytest.skip("缺少镜像")
    from k3ii.engine.cpu import Cpu

    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    return core2boot.boot(cpu)


@need_machine
def test_second_core_takes_the_not_a9_path(result):
    "复位向量必须判出「我不是 Cortex-A9」，否则整条协议不成立。"
    assert result["handoff"] == 0xA55A5AA5, "交班字不对：%r" % (result["handoff"],)
    assert 0x02000228 in result["milestones"], "没走到 bne（判身份）"
    assert 0x02000424 in result["milestones"], "没进自旋"


@need_machine
def test_all_nine_milestones_reached(result):
    missing = [a for a, _ in core2boot.MILESTONES if a not in result["milestones"]]
    assert missing == [], "没走到的里程碑：%s" % ["0x%08X" % a for a in missing]
    assert result["ok"] is True


@need_machine
def test_sixteen_kib_copy_is_byte_identical(result):
    assert result["copy_equal"] is True, "0x020CC000 -> 0x40000000 的 16 KiB 拷贝不相等"


@need_machine
def test_entry_is_reset_vector_not_0x02020100():
    "入口必须是 0x02000200 —— 旧模型直接用 0x02020100，跳过了身份判定，必死。"
    assert core2boot.ENTRY == 0x02000200
    assert core2boot.SPIN_LD == 0x02000424


@need_machine
def test_runs_well_past_the_copy(result):
    "过了拷贝里程碑之后还要继续跑一段（说明不是撞到预算就停）。"
    assert result["ins"] > 100_000
    assert result["milestones"][0x020214FC] < result["ins"]
