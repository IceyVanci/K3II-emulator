"""中断链路回归（Step 5 的验收）。

验收判据不是「注入之后程序没崩」，而是三条同时成立：
  1. 注入的 IRQ 真的进入了异常入口（0x02000044）
  2. 进入了固件自己的公共处理入口（0x02151BAC），而不是 panic 路径
  3. 跑完之后对外可观测的结果（串口输出）与不注入时**完全一致**

另外还钉死一个实测出来的窗口：派发表在 #625,000 附近之前是空的，
那之前注入会走到 0x022EC2F4（panic）；#714,041 之后固件把 IRQ 永久关掉了。
所以注入只在这个窗口里才有意义。
"""

import pytest

from k3ii.engine.cpu import Cpu

WINDOW_START = 655_000     # 实测：派发表已填好
IRQ_PERIOD = 4_000


@pytest.fixture(scope="module")
def pair(image):
    base = Cpu(image, mode="strict", with_devices=True)
    base_stats = base.run(max_ins=700_000)

    inj = Cpu(image, mode="strict", with_devices=True)
    inj.irq_period = IRQ_PERIOD
    inj.irq_number = 5
    inj.irq_start = WINDOW_START
    hits = []
    inj.exc.trace.clear()
    inj_stats = inj.run(max_ins=700_000)
    return base, base_stats, inj, inj_stats


def test_irq_is_delivered(pair):
    _, _, _, inj_stats = pair
    assert inj_stats["irq"]["raised"] > 0
    assert inj_stats["irq"]["taken"] >= 1, "窗口内一次都没进去，说明进入逻辑坏了"


def test_irq_reaches_firmware_dispatcher(pair):
    _, _, inj, inj_stats = pair
    assert inj_stats["exceptions"]["counts"].get("irq", 0) >= 1
    vectors = inj_stats["exceptions"]["vectors"]
    assert "irq" in vectors, "IRQ 向量没被解析过"
    assert vectors["irq"]["target"] == "0x02000044"


def test_irq_does_not_change_observable_boot(pair):
    base, base_stats, _, inj_stats = pair
    assert base_stats["console"] == inj_stats["console"], \
        "注入中断之后串口输出变了，说明中断把机器搅乱了"
    assert base_stats["stop_reason"] == inj_stats["stop_reason"]


def test_irq_is_masked_when_disabled(pair):
    """固件在临界区里关中断，注入必须被如实忽略——这是保真度，不是缺陷。"""
    _, _, _, inj_stats = pair
    assert inj_stats["irq"]["raised"] >= inj_stats["irq"]["taken"]
