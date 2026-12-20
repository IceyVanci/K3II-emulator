
"""按键真的被固件上层「收到」的行为验收（§77）。

这一组测的不是「我们算出了什么」，而是「固件的执行路径变了」：
同一份开发流程跑两遍，唯一变量是 0xD0002054 的 bit1（S2 全按，低电平=按下）。

实测（600k 条）：发事件分支 0x02560858 在未按时 0 次、按下时 3 次。
为了让测试时间可控，这里用 400k；判据写成「按下时严格更多」，不钉绝对值。
"""

import pathlib

import pytest

from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"

S2_REG = 0xD0002054
S2_MASK = 0x02
BRANCH_TAKEN = 0x02560858     # bleq 0x0270C3CC —— 只有「按下」才会走到
READ_S2 = (0x0256083C, 0x025607CC)


@pytest.fixture(scope="module")
def cpu_factory():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    img = IMAGE.read_bytes()
    snap = S.read(str(SNAP))
    return lambda: S.restore(img, snap, mode="strict", with_devices=True)[0]


def _run(s2_low, budget, hook_addrs):
    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_PC
    cpu = _factory()
    uc = cpu.mu
    pad = KeyPad(cpu)
    # 低有效：按下 = 该位清 0
    pad.set_level(S2_REG, S2_MASK, 0 if s2_low else 1)
    hits = {a: 0 for a in hook_addrs}
    seen_gpio = set()

    def hook(u, address, size, user):
        if address in hits:
            hits[address] += 1

    def rhook(u, access, address, size, value, user):
        if 0xD0002000 <= address < 0xD0002100:
            seen_gpio.add(address)

    from unicorn import UC_HOOK_MEM_READ
    h1 = uc.hook_add(UC_HOOK_CODE, hook)
    h2 = uc.hook_add(UC_HOOK_MEM_READ, rhook)
    cpu._stop_reason = ""
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + budget)
    uc.hook_del(h1)
    uc.hook_del(h2)
    return hits, seen_gpio


_factory = None


def _setup(factory):
    global _factory
    _factory = factory


def test_pressed_s2_changes_the_firmware_branch(cpu_factory):
    """按下 S2 时，固件走的「发事件」分支必须比未按时多。"""
    _setup(cpu_factory)
    high, _ = _run(False, 400_000, [BRANCH_TAKEN] + list(READ_S2))
    low, _ = _run(True, 400_000, [BRANCH_TAKEN] + list(READ_S2))
    assert sum(high[a] for a in READ_S2) > 0, "快门任务压根没跑到 S2 读取点"
    assert low[BRANCH_TAKEN] > high[BRANCH_TAKEN], (
        "按下时发事件分支 %d 次，未按时 %d 次" % (low[BRANCH_TAKEN], high[BRANCH_TAKEN]))


def test_a9_only_reads_the_af_s2_register(cpu_factory):
    """A9 侧只读 0xD0002054；S1(0xD000200C) 与矩阵选通(0xD0002004) 它从不碰。"""
    _setup(cpu_factory)
    _, seen = _run(False, 200_000, [])
    assert seen, "A9 在 200k 条里没有读 GPIO 区"
    assert seen == {S2_REG}, "意外读到别的 GPIO 偏移: %s" % (sorted(seen),)
