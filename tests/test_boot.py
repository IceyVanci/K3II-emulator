"""端到端回归：固件必须能跑到设定的指令预算且不撞未知地址。

这里的数字是「基线」，不是「目标」：改动一旦让它倒退，说明有模型被改坏了。
"""

import pytest

from k3ii.engine.cpu import Cpu

# 当前已验证基线（strict：未建模地址一律拒绝）
BASELINE = 400_000


@pytest.fixture(scope="module")
def boot(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=BASELINE)
    return cpu, stats


def test_reaches_budget(boot):
    _, stats = boot
    assert stats["instructions"] == BASELINE
    assert stats["stop_reason"] == "max-instructions"


def test_no_unknown_memory_access(boot):
    cpu, _ = boot
    bad = [r for r in cpu.journal.records if r.region == "UNMAPPED"]
    assert bad == [], "撞到未建模地址: %s" % (bad[0] if bad else None)


def test_svc_round_trip(boot):
    _, stats = boot
    exc = stats["exceptions"]
    assert exc["counts"].get("svc", 0) > 100
    # 至少 3 个不同 SVC 号被派发过 —— 说明分发表已建好，且每次都能返回
    # （具体是哪 3 个随预算增长会变，所以不写死号码）
    assert len(exc["svc_numbers"]) >= 3


def test_device_writes_happen(boot):
    _, stats = boot
    assert stats["device_writes"] > 500     # 实测 400k 时 687 次


def test_console_stays_quiet_this_early(boot):
    # 400k 时还没到打印阶段；如果这里突然有输出，说明执行路径变了
    _, stats = boot
    assert stats["console_chars"] == 0
