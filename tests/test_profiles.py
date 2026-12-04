"""profiles：同一块地址上的多套互斥假设，用参数切换，历史不丢。

来自 GFX 的 catalog/devices/soc-panel.yaml（见 docs/PENTAX-K3II-GFX借鉴分析 §2.3）：
对方同一个面板控制器同时挂着 disabled / once / twice / repeatable / experimental 五套假设。

我们过去是"改代码 -> 跑 -> 再改"，假设随代码一起被覆盖掉，没法回头对照。
这里测的就是"切换假设能真的改变行为，而且不认识的假设会立刻报错"。
"""

import pytest

from k3ii.board import load
from k3ii.devices.shadow import ShadowDevice


def _dev(**kw):
    return ShadowDevice("t", 0x4000, 0x1000, **kw)


def test_profile_can_remove_force():
    """profile 是整体替换而不是逐键合并——这样才能表达"去掉一条 force"。"""
    base = dict(force={0x24: 1}, profiles={"on": {}, "off": {"force": {}}})
    a = _dev(**base)
    assert a.profile == "off" or a.profile == "on"
    a = _dev(force={0x24: 1}, profiles={"on": {}, "off": {"force": {}}}, profile="on")
    a.write(0x24, 0)
    assert a.word(0x24) == 1

    b = _dev(force={0x24: 1}, profiles={"on": {}, "off": {"force": {}}}, profile="off")
    b.write(0x24, 0)
    assert b.word(0x24) == 0


def test_profile_can_remove_self_clear():
    kw = dict(self_clear={0x2C: 0x01000000},
              profiles={"clear": {}, "sticky": {"self_clear": {}}})
    a = _dev(**kw, profile="clear")
    a.write(0x2C, 0xFFFFFFFF)
    assert a.word(0x2C) == 0xFEFFFFFF

    b = _dev(**kw, profile="sticky")
    b.write(0x2C, 0xFFFFFFFF)
    assert b.word(0x2C) == 0xFFFFFFFF


def test_unknown_profile_fails_loudly():
    """写错 profile 名字必须立刻报错，不能静默退回默认值。"""
    with pytest.raises(ValueError):
        _dev(profiles={"a": {}}, profile="nope")
    d = _dev(profiles={"a": {}}, profile="a")
    with pytest.raises(ValueError):
        d.set_profile("nope")


def test_board_declares_the_expected_profiles():
    """板级里已有的 profile 必须能被加载器读到（防止 JSON 与代码脱节）。"""
    b = load("k3ii")
    byname = {d["name"]: d for d in b["devices"]}
    assert "ready-not-forced" in byname["ddrreg"]["profiles"]
    assert "busy-sticky" in byname["imgproc0"]["profiles"]
    for d in b["devices"]:
        if d["profiles"]:
            assert d["profile"] in d["profiles"], d["name"]

