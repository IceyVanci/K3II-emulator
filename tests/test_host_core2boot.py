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


@need_machine
def test_mmu_modes_declared():
    "两种 MMU 模式都必须显式声明（strict=真机语义 / off=诊断），拼错要报错。"
    assert core2boot.MMU_MODES == ("strict", "off")
    assert core2boot.SCTLR_WRITE == 0x020B4D44
    assert core2boot.SCTLR_NEXT == 0x020B4D48
    with pytest.raises(ValueError):
        core2boot.boot(None, mmu="bogus")


@need_machine
def test_diag_mode_skips_exactly_one_sctlr_write():
    "诊断模式（mmu=off）必须且只能跳过第 16,480 条那次 SCTLR 写，并因此能过 C 启动里程碑。"
    from k3ii.engine.cpu import Cpu

    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    res = core2boot.boot(cpu, max_ins=30_000, mmu="off")
    assert res["mmu"] == "off"
    assert res["skipped_sctlr"] == 1, "跳过的 SCTLR 写次数应为 1，实际 %r" % (res["skipped_sctlr"],)
    assert 0x020214FC in res["milestones"], "诊断模式没走到 C 启动里程碑"


@need_machine
def test_strict_mode_does_not_skip_anything():
    "严格模式不许跳过任何指令（跳过会改变真机语义）。"
    from k3ii.engine.cpu import Cpu

    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    res = core2boot.boot(cpu, max_ins=30_000, mmu="strict")
    assert res["mmu"] == "strict"
    assert res["skipped_sctlr"] == 0


@need_machine
def test_strict_mode_reports_the_firmware_fatal_path(result):
    "严格模式必须把固件的致命路径如实报出来（E46/E48）：pabt @0x3C，来自 0x0100F3A8，User 模式。"
    f = result.get("fatal")
    assert f, "严格模式应记录 fatal（固件 pabt 路径），实际 %r" % (f,)
    assert f["kind"] == "prefetch_abort"
    assert f["pc"] == 0x0000003C, "致命点应是 0x3C，实际 0x%08X" % f["pc"]
    assert f["from_pc"] == 0x0100F3A8, "应记录来自哪条指令，实际 0x%08X" % f["from_pc"]
    assert f["mode"] == 0x10, "当时是 User 模式，实际 0x%02X" % f["mode"]
    # 【E48 更正】固件原文是 "C Core Prefech Abort before PC-<LR>!"（Prefech 是固件自己的拼写），
    # 打印值是 LR = 故障地址 + 4 = 0x40，不是故障地址 0x3C 本身。
    assert f["firmware_says"] == "C Core Prefech Abort before PC-00000040!\r\n", f["firmware_says"]
    assert "LR" in (f.get("note") or ""), "必须说明打印的是 LR 而不是故障地址（E48）"


@need_machine
def test_default_boot_does_not_execute_the_fatal_handler(result):
    "默认严格模式只如实报告，不执行固件致命处理器（fatal_exec 默认关）。"
    assert result.get("fatal_exec") is None, "默认不该执行致命处理器，实际 %r" % (result.get("fatal_exec"),)


@need_machine
def test_fatal_exec_runs_the_firmware_handler():
    """E48：把 pabt 投递到固件自己的向量（0x0C -> 0x3764）后，处理器真的执行并打印原文。

    两处宿主辅助都只改运行期内存：清页表 XN 位、补 USIO TX-ready。
    """
    from k3ii.engine.cpu import Cpu

    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    res = core2boot.boot(cpu, max_ins=600_000, mmu="strict", fatal_exec=True)
    fe = res.get("fatal_exec")
    assert fe, "fatal_exec=True 应返回执行结果"
    assert fe["text"] == "C Core Prefech Abort before PC-00000040!\r\n", repr(fe["text"])
    assert fe["uart_writes"] == 42, "UART 半字写应为 42 次，实际 %r" % (fe["uart_writes"],)
    assert fe["loop_pc"] == 0x0000376C, "应停在 0x376C 的 b .，实际 %r" % (fe["loop_pc"],)
    assert fe["post_ins"] > 2_000, "投递后应执行上千条，实际 %r" % (fe["post_ins"],)
    assert len(fe["assists"]) == 3
    assert any("XN" in a for a in fe["assists"]), fe["assists"]
    assert any("TX-ready" in a for a in fe["assists"]), fe["assists"]
    assert fe["entry"].startswith("0x0C -> 0x3764"), fe["entry"]
    # 同一份宿主仍然要在默认模式下报告原路径（两种模式互不影响）
    assert res["fatal"] and res["fatal"]["pc"] == 0x3C


@need_machine
def test_fatal_exec_rejects_diag_mode():
    "诊断模式不经过 pabt 路径，fatal_exec 必须显式拒绝而不是静默无效。"
    with pytest.raises(ValueError):
        core2boot.boot(None, mmu="off", fatal_exec=True)


@need_machine
def test_svc_firmware_mode_routes_svc_through_the_firmware_vector():
    """E52：SVC 走固件自己的向量（0x08 -> 0x377C），里程碑必须与直投一致。

    需要两处显式标注的宿主辅助：运行期清页表 XN 位、补 CP15 c7 维护完成语义。
    """
    from k3ii.engine.cpu import Cpu

    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    res = core2boot.boot(cpu, max_ins=600_000, mmu="strict", svc_mode="firmware")
    sv = res.get("svc_firmware")
    assert sv, "svc_mode='firmware' 应返回统计"
    assert sv["redirected"] > 1_000, "应有一千多次 SVC 被改投到向量"
    assert sv["handler_hits"] == sv["redirected"], "每次改投都应进固件 SVC 入口 0x377C"
    assert sv["dispatch_hits"] > 900, "SVC 0..5 应继续走到共享分派器"
    assert sum(sv["waits"].values()) >= 1, "至少应遇到一次 cache 维护等待循环"
    assert sv["xn_cleared"] is True
    assert 0x020214FC in res["milestones"], "里程碑应与直投一致（C 启动）"
    # 【E53 实测】清 XN 后 0x3C 在 User 模式也能取指（Unicorn 不按 AP 判取指）——
    # 所以本模式在整个 600k 预算内不再出现 pabt，fatal 必须为 None。
    # 这是与 direct 的**显式差异**，不能当成"掉了一条断言"。
    assert res["fatal"] is None, "svc_mode='firmware' 已清 XN，不该再报 pabt：%r" % (res["fatal"],)


@need_machine
def test_svc_mode_rejects_bad_values():
    with pytest.raises(ValueError):
        core2boot.boot(None, svc_mode="bogus")
    with pytest.raises(ValueError):
        core2boot.boot(None, mmu="off", svc_mode="firmware")


@need_machine
def test_diag_mode_has_no_fatal_path():
    "诊断模式（MMU 不开）不该出现 fatal：它本来就绕过了那条路径。"
    from k3ii.engine.cpu import Cpu

    cpu = Cpu(IMAGE.read_bytes())
    cpu.timer_enable = False
    res = core2boot.boot(cpu, max_ins=30_000, mmu="off")
    assert res.get("fatal") is None, "诊断模式不应记录 fatal，实际 %r" % (res.get("fatal"),)
