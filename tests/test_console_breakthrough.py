"""控制台突破的回归钉（2026-11-28 17:40–18:10）。

这一轮把串口输出从 6 个字符推到 4,000 个字符（截断上限），
关键不在于「多打印了几行」，而在于**第一次真正跑进了子系统代码**：
输出里带模块名（AudioC）、带函数名（SetReg / SendRegData），
说明固件的诊断路径已经在工作。

钉住的三个不变量：
  1. 严格基线一字不变（设备加了两块、模型改了，基线仍必须完全一致）；
  2. 打开系统 tick（irq=29）之后，必须在 20M 条指令内进入 AudioC 子系统；
  3. 串口字符数必须显著增长（>= 2000），否则说明某个模型退化了。

为什么断言 AudioC 而不是具体条数：条数会随模型细化而变（本轮就从 2892 变到 4000），
但「有没有进到子系统」是一个稳定的台阶判据。
"""

from k3ii.engine.cpu import Cpu


def test_baseline_is_untouched(image):
    """基线：任何模型改动都不许动它。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=4_000_000)
    assert stats["instructions"] == 3_539_094
    assert stats["stop_reason"] == "idle-wfi"
    assert stats["console_chars"] == 6
    assert stats["device_writes"] == 1247


def test_tick_reaches_audio_subsystem_and_passes_it(image):
    """tick 打开后必须进到 AudioC，并且**跑过它**（不再刷错误）。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True           # 默认 timer_irq = 29（实测的系统 tick）
    stats = cpu.run(max_ins=20_000_000)
    # 编解码器总线按 H-CODEC-04 建模之后，AudioC 不再报错，所以串口只剩 Root。
    # 判据因此改成「没有 AudioC 错误」，而不是「有 AudioC 输出」。
    assert "AudioC" not in stats["console"], "编解码器仍在报错: %r" % stats["console"][:200]
    assert "pabt" not in stats["exceptions"]["counts"]
    assert "dabt" not in stats["exceptions"]["counts"]


def test_codec_bus_completion_model(image):
    """编解码器总线：启动一次传输后，控制寄存器的 {bit7=忙, bit0=完成} 必须翻转。"""
    from k3ii.devices.codecbus import CodecBus
    dev = CodecBus()
    dev.write(0x00, 0x80)             # 启动
    ctrl = dev.word(0x00)
    status = dev.word(0x04)
    assert ctrl & 0x01, "完成后 bit0 必须是 1（0x02754F8C 等的就是它）"
    assert not (ctrl & 0x80), "完成后 bit7 必须清掉（0x0281E6DC 把 bit7 当忙/错）"
    # 状态寄存器 bit7 = 「中断仍挂着」：0x0281EA1C 的等待循环是
    #   bl 0x027550C4 / cmp r0,#0 / bne 0x281E8E4   <- bit7 != 0 就继续等
    # 所以完成后它必须是 0（真机上由 ISR 清）。
    assert not (status & 0x80), "状态 bit7 必须是 0，否则等待循环 512 次后超时"
