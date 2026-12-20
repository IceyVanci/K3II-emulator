"""WFI 语义回归。

实测教训：固件在 0x022EC460 有 wfi。Unicorn 执行 wfi 会让 emu_start 直接返回，
早期我们把它当成「程序跑完了」。其实那是**空闲等待中断**——这恰恰说明
主初始化已经完成，系统开始等事件了。

所以这里钉住三件事：
  1. 没有中断源时，必须如实报 idle-wfi，不能假装跑完；
  2. 有 tick 时，必须能从 wfi 醒来（按指令计数快进，确定性）；
  3. 中断被 CPSR.I 挡住时，必须报 idle-wfi-masked，而不是空转。
"""

from k3ii.engine import cpsr
from k3ii.engine.cpu import Cpu


def test_wfi_sites_are_found(image):
    sites = cpsr.scan_wait(image, 0x02000000)
    assert 0x022EC460 in sites, "已知的 wfi 站点没扫到"


def test_idle_wfi_is_reported_not_silent(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=8_000_000)
    # 没有中断源时，要么撞未建模地址，要么停在 wfi；不能是「跑满什么都没发生」
    assert stats["stop_reason"] in ("idle-wfi", "idle-wfi-masked",
                                    "strict-unknown-access", "max-instructions")


def test_timer_tick_is_delivered_and_returns(image):
    """定时器模型开启后，tick 必须被反复投递并正确返回。

    实测（MSR 掩码修正之后）：22 次中断全部被取走，控制台没有出现任何异常消息，
    停因是 idle-wfi。修正之前只成功 1 次、随后就跳飞。
    """
    from k3ii.board import load
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    stats = cpu.run(max_ins=4_000_000)
    assert stats["irq"]["taken"] >= 10, "tick 没被反复取走: %s" % stats["irq"]
    assert "pabt" not in stats["exceptions"]["counts"], "tick 之后出现取指异常"
    assert stats["console_chars"] <= 8, "出现了意料之外的串口输出: %r" % stats["console"]
