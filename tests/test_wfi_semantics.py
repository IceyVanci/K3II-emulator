"""WFI 架构语义的回归。

按 ARM 架构：WFI 只要**有中断事件**就会醒来；CPSR.I 置位只是让 CPU 不把中断取走，
醒来后继续执行下一条。原先模型在 I 置位时直接判「永远睡着」，那是错的。

这条修好之后，空闲循环会按硬件语义原地转，而不是伪装成「系统停机」。
"""


def test_wfi_stops_when_no_event_source(image):
    """没有中断源时，WFI 之后确实永远不会醒——这时停下并报 idle-wfi 是对的。"""
    from k3ii.engine.cpu import Cpu
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=4_000_000)
    assert stats["stop_reason"] in ("idle-wfi", "idle-wfi-masked")
    assert stats["timer_ticks"] == 0


def test_wfi_keeps_running_with_timer(image):
    """有定时器时，空闲循环应该持续转，而不是停在第一次 WFI。"""
    from k3ii.engine.cpu import Cpu
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    stats = cpu.run(max_ins=6_000_000)
    assert stats["instructions"] == 6_000_000, "空闲循环没有继续转"
    assert stats["timer_ticks"] > stats["irq"]["taken"], \
        "应当存在「醒来但没取走」的 tick（CPSR.I 置位窗口）"
    assert "pabt" not in stats["exceptions"]["counts"]
