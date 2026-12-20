"""电平中断的挂起语义（回归）。

修掉的缺陷：中断线是**电平**的——定时器一溢出就一直拉着，直到被应答为止。
原模型只在「周期整数点那一条指令」上试探 CPSR.I，而固件空闲循环留给 I=0 的
窗口只有 1 条指令：

    02151A2C  wfi
    02151A30  msr  cpsr_c, #0x13   <- 清 I
    02151A34  msr  cpsr_c, #0x93   <- 立刻置 I
    02151A38  ldr  r8, [r4, #4]

于是每个 tick 都在“I=1 的那一条指令”上被试探、然后被静默丢掉：
20,000,000 条指令 / 193 次 tick，只有 20 次真正进过处理程序。

修复后同一条中断被取走 110 次。两个不变量必须同时成立：
  1. 大批 tick 能被取走（线是保持的，窗口再窄也不丢）；
  2. tick 次数 > 取走次数（电平中断**会合并**，不会排队——这是硬件语义，
     不是丢事件。若 equal，说明我们把电平当边沿做了队列）。
"""

from k3ii.engine.cpu import Cpu


def test_level_irq_survives_narrow_window(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    stats = cpu.run(max_ins=20_000_000)
    assert stats["irq"]["taken"] >= 100, "tick 仍在大批丢失: %s" % stats["irq"]
    assert "pabt" not in stats["exceptions"]["counts"]
    assert "dabt" not in stats["exceptions"]["counts"]


def test_level_irq_coalesces_does_not_queue(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    stats = cpu.run(max_ins=20_000_000)
    assert stats["timer_ticks"] > stats["irq"]["taken"], \
        "电平中断被当成边沿排队了: ticks=%d taken=%d" % (
            stats["timer_ticks"], stats["irq"]["taken"])


def test_pending_line_is_latched_not_dropped(image):
    """I 置位时拉高的线必须留在挂起位里，等清 I 之后仍能取走。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    assert hasattr(cpu, "_pending_irq")
    assert cpu._pending_irq is None
    cpu.raise_irq(27)
    # raise_irq 是显式注入，进不去时线必须还挂着
    if cpu.irqs_taken == 0:
        assert cpu._pending_irq == 27
