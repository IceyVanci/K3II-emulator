"""引擎快照：恢复后必须与「不恢复直跑」逐字段一致。

为什么这条测试是硬门槛（来自 GFX 的借鉴，见 docs/PENTAX-K3II-GFX借鉴分析）：
  快照的价值全在"便宜且等价"。只要等价性有一点裂缝，所有基于快照的结论都不可信，
  而且这种错误是**静默**的——看起来跑得动，其实跑的是另一条路径。

本项目在本轮就踩到三次：
  1. TPIDRURO（c13,c0,3）没保存 -> 恢复后 R0 读出的是一段指令字；
  2. TPIDRURW（c13,c0,2）没保存 -> IRQ 栈上一格从 0x40A0DF60 变成 0；
  3. TPIDRPRW（c13,c0,4）Python 绑定没导出，且第一次编码写错（把 c0,4 写成 c0,2）。
  三次都是靠"跑若干条指令后比对状态"才暴露的，不是靠看起来对不对。
"""

import pathlib

import pytest

from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu

CHECK_IN = 200_000
EXTRA = 50_000


def _new(image):
    cpu = Cpu(image, mode="strict", with_devices=True, track_pages=True)
    cpu.timer_enable = True
    cpu.run(max_ins=CHECK_IN)
    return cpu


def _diff(a, b):
    bad = []
    if set(a.pages) != set(b.pages):
        bad.append("页集合 +%d -%d" % (len(set(a.pages) - set(b.pages)),
                                       len(set(b.pages) - set(a.pages))))
    for addr in set(a.pages) & set(b.pages):
        if a.pages[addr] != b.pages[addr]:
            bad.append("页 0x%08X" % addr)
    for k in a.regs:
        if a.regs[k] != b.regs.get(k):
            bad.append("寄存器 %s" % k)
    for k in a.counters:
        if a.counters[k] != b.counters.get(k):
            bad.append("计数器 %s" % k)
    da, db = dict(a.devices), dict(b.devices)
    for name in da:
        if da[name] != db.get(name):
            bad.append("设备 %s" % name)
    return bad


def test_restore_is_exact(image):
    """恢复后自证：寄存器、设备、页、计数器全部一致。"""
    cpu = _new(image)
    snap = S.save(cpu, label="t")
    fresh, _ = S.restore(image, snap, mode="strict", with_devices=True)
    assert S.verify(fresh, snap) == []


def test_restore_then_resume_matches_direct(image):
    """恢复后继续跑 = 不恢复继续跑。这是快照唯一的验收标准。"""
    src = _new(image)
    snap = S.save(src)

    src.resume(CHECK_IN + EXTRA)
    direct = S.save(src)

    fresh, _ = S.restore(image, snap, mode="strict", with_devices=True)
    fresh.resume(CHECK_IN + EXTRA)
    restored = S.save(fresh)

    assert _diff(direct, restored) == []


def test_file_roundtrip(image):
    """落盘再读回，内容必须一模一样（跨进程探针靠它）。

    不用 pytest 的 tmp_path：本机沙箱不允许写系统临时目录（实测 WinError 5），
    所以写到仓库内的 _checkpoints/ 下。
    """
    d = pathlib.Path(__file__).resolve().parents[1] / "_checkpoints"
    d.mkdir(exist_ok=True)
    path = str(d / "test_snapshot.k3s")
    cpu = _new(image)
    snap = S.save(cpu, label="file")
    n = S.write(path, snap)
    back = S.read(path)
    assert back.pages == snap.pages
    assert back.regs == snap.regs
    assert back.counters == snap.counters
    assert dict(back.devices) == dict(snap.devices)
    assert back.journal_start == snap.journal_start
    assert n > 0


def test_save_requires_tracking(image):
    """没开写页跟踪就必须报错，不能静默给一个不完整快照。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    with pytest.raises(RuntimeError):
        S.save(cpu)


def test_hidden_cp15_registers_roundtrip(image):
    """TPIDRURW / TPIDRPRW 不在 Python 绑定里，必须靠注入指令存取。"""
    cpu = _new(image)
    for name in ("TPIDRURW", "TPIDRPRW"):
        before = S.read_hidden(cpu, name)
        S.write_hidden(cpu, name, 0x1234ABCD)
        assert S.read_hidden(cpu, name) == 0x1234ABCD
        S.write_hidden(cpu, name, before)
        assert S.read_hidden(cpu, name) == before


def test_probing_does_not_change_ins(image):
    """存取隐藏寄存器会执行两条指令，但绝不能让 ins 前进。"""
    cpu = _new(image)
    n0 = cpu.ins
    for _ in range(5):
        S.read_tpidrprw(cpu)
    assert cpu.ins == n0

