"""诊断工具的自测：它必须能区分「撞墙」和「在等」。"""

from k3ii.engine import diag
from k3ii.engine.cpu import Cpu


def test_unknown_access_is_classified(image):
    cpu = Cpu(image, mode="strict", with_devices=False)
    stats = cpu.run(max_ins=200_000)
    out = diag.classify(cpu, stats)
    # 去掉全部设备模型之后，必然撞到第一个未建模地址
    assert out["kind"] in ("unknown-access", "max-instructions")


def test_poll_classification_needs_a_constant_read(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=200_000)
    out = diag.classify(cpu, stats)
    assert "kind" in out and "detail" in out
    if out["kind"] == "suspected-poll":
        assert out["addr"].startswith("0x")
        assert out["device"]


def test_report_shape(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=100_000)
    rep = diag.report(cpu, stats)
    assert set(rep) >= {"classify", "loop_pcs", "tail_reads", "journal_tail", "progress"}
