# -*- coding: utf-8 -*-
"""v23.0：独立虚拟前/后拨轮的纯逻辑 + TkApp 接线测试（不依赖 Tk 根窗口）。"""

from types import SimpleNamespace

import pytest

from k3ii.ui.hostparams import HostParams, PARAM_ORDER
from k3ii.ui.hostdials import (DIAL_CENTER, DIAL_CENTER_HIT_RADIUS, DIAL_DEFAULTS, DIAL_LABELS,
                               DIAL_ORDER, DIAL_SHORT, MODE_DIAL_DEFAULTS, TARGET_CYCLE,
                               HostDials, dial_angle, dial_center_hit)
from k3ii.ui import realscreen as R


def test_host_dials_defaults_independent_turn_and_clamp():
    hp = HostParams()
    hd = HostDials(hp)
    rows = hd.rows()
    assert tuple(r["dial"] for r in rows) == DIAL_ORDER == ("front", "rear")
    assert DIAL_LABELS == {"front": "前拨轮", "rear": "后拨轮"}
    assert DIAL_SHORT == {"front": "前", "rear": "后"}
    assert DIAL_DEFAULTS == {"front": "shutter", "rear": "aperture"}
    assert hd.target("front") == "shutter" and hd.target("rear") == "aperture"
    assert hd.target_label("front") == "快门速度" and hd.target_label("rear") == "光圈"
    f, r = rows
    assert f["label"] == "前拨轮" and f["short"] == "前" and f["value"] == "1/4000"
    assert f["changed"] is False and f["index"] == 1 and f["count"] == 14
    assert f["can_prev"] is True and f["can_next"] is True
    assert f["angle"] == dial_angle(1, 14)
    assert r["label"] == "后拨轮" and r["short"] == "后" and r["value"] == "F 5.6"
    assert r["target"] == "aperture" and r["target_label"] == "光圈"
    assert r["index"] == 2 and r["count"] == 7 and r["angle"] == dial_angle(2, 7)
    # 前拨轮 -1：只动 shutter；后拨轮 target/值不动。到端点再转 False 且值不变。
    assert hd.turn("front", -1) is True
    assert hp.value("shutter") == "1/8000" and hp.value("aperture") == "F 5.6"
    assert hd.target("front") == "shutter" and hd.target("rear") == "aperture"
    assert hp.changed_keys() == ("shutter",)
    assert hd.turn("front", -1) is False and hp.value("shutter") == "1/8000"
    assert hd.rows()[0]["changed"] is True and hd.rows()[0]["index"] == 0
    assert hd.rows()[0]["can_prev"] is False and hd.rows()[0]["angle"] == dial_angle(0, 14)
    # 后拨轮 +1：只动 aperture（F5.6 -> F8.0），前拨轮 target 未被影响。
    assert hd.turn("rear", 1) is True
    assert hp.value("aperture") == "F 8.0" and hp.value("shutter") == "1/8000"
    assert hp.changed_keys() == ("shutter", "aperture")
    assert hd.rows()[1]["value"] == "F 8.0" and hd.rows()[1]["changed"] is True
    assert hd.rows()[1]["angle"] == dial_angle(3, 7)
    # 一次步进多格：clamp 到端点，返回值/值正确。
    assert hd.turn("rear", 99) is True and hp.value("aperture") == "F 22"
    assert hd.turn("rear", 1) is False and hp.value("aperture") == "F 22"


def test_host_dials_target_cycle_assign_none_and_reset():
    hp = HostParams()
    hd = HostDials(hp)
    # cycle：front 从 shutter → aperture（PARAM_ORDER 下一项）；rear 不受影响。
    assert hd.cycle_target("front", 1) == "aperture"
    assert hd.target_label("front") == "光圈" and hd.target("rear") == "aperture"
    assert hd.cycle_target("rear", -1) == "shutter"
    assert hd.target_label("rear") == "快门速度"
    # 只改 target，不改任何参数值；转动后才作用于新 target。
    assert hp.changed_keys() == () and hd.rows()[0]["changed"] is False
    assert hd.assign("front", "wb") is True and hd.target("front") == "wb"
    assert hd.target_label("front") == "白平衡"
    assert hd.assign("front", "wb") is False
    assert hd.turn("front", 1) is True and hp.value("wb") == "MAWB"
    assert hp.value("shutter") == "1/4000" and hp.value("aperture") == "F 5.6"
    # 16 参数 + 未指派：循环一整圈能见到全部候选并回到起点。
    hd2 = HostDials(HostParams())
    start = hd2.target("front")
    seen = [start]
    for _ in range(len(TARGET_CYCLE)):
        seen.append(hd2.cycle_target("front", 1))
    assert seen[-1] == start and len(seen) == len(TARGET_CYCLE) + 1
    assert set(seen[:-1]) == set(PARAM_ORDER) | {None}
    assert None in seen and "exposure_mode" in seen and "flash_mode" in seen
    # 未指派：不加更改，turn/reset_value no-op，rows 给出占位。
    hd3 = HostDials(HostParams())
    assert hd3.assign("front", None) is True
    row = hd3.rows()[0]
    assert row["target"] is None and row["target_label"] == "（未指派）"
    assert row["value"] == "—" and row["changed"] is False and row["count"] == 1
    assert row["can_prev"] is False and row["can_next"] is False and row["angle"] == dial_angle(0, 1)
    assert hd3.turn("front", 1) is False and hd3.reset_value("front") is False
    assert hd3.cycle_target("front", 1) == "exposure_mode"    # None 后回绕到第一个参数
    # reset_target / reset_targets
    hd4 = HostDials(HostParams())
    hd4.cycle_target("front", 2); hd4.cycle_target("rear", 3)
    assert hd4.reset_target("front") is True and hd4.target("front") == "shutter"
    assert hd4.reset_target("front") is False and hd4.target("rear") != "aperture"
    assert hd4.reset_targets() is True
    assert hd4.target("front") == "shutter" and hd4.target("rear") == "aperture"
    assert hd4.reset_targets() is False
    # 构造时可显式指定 targets；非法 dial/key 抛 KeyError。
    hd5 = HostDials(HostParams(), targets={"front": "iso", "rear": "flash_mode"})
    assert hd5.target("front") == "iso" and hd5.target("rear") == "flash_mode"
    with pytest.raises(KeyError):
        hd5.turn("top", 1)
    with pytest.raises(KeyError):
        hd5.target("top")
    with pytest.raises(KeyError):
        hd5.assign("front", "nope")
    with pytest.raises(KeyError):
        HostDials(HostParams(), targets={"front": "nope"})


def test_host_dials_reset_value_only_touched_target_and_geometry():
    hp = HostParams()
    hd = HostDials(hp)
    assert hd.turn("front", -1) is True            # shutter 1/8000
    assert hd.turn("rear", 1) is True              # aperture F8.0
    assert hd.turn("rear", 1) is True              # aperture F11
    assert hp.value("aperture") == "F 11" and hp.value("shutter") == "1/8000"
    # 轮心点击=只重置该拨轮 target 对应参数；另一只拨轮的参数保留。
    assert hd.reset_value("front") is True
    assert hp.value("shutter") == "1/4000" and hp.value("aperture") == "F 11"
    assert hp.changed_keys() == ("aperture",)
    assert hd.rows()[0]["changed"] is False and hd.rows()[1]["changed"] is True
    assert hd.reset_value("front") is False
    assert hd.reset_value("rear") is True and hp.changed_keys() == ()
    assert hp.value("aperture") == "F 5.6" and hd.rows()[1]["changed"] is False
    assert hd.reset_value("rear") is False
    # 指针角度：0% 左下 135° → 50% 正上 270° → 100% 右下 405°（屏幕坐标 y 向下）。
    assert dial_angle(0, 5) == 135.0 and dial_angle(4, 5) == 405.0
    assert dial_angle(2, 5) == 270.0 and dial_angle(0, 1) == 270.0
    assert dial_angle(-9, 5) == 135.0 and dial_angle(99, 5) == 405.0
    vals = [dial_angle(i, 9) for i in range(9)]
    assert vals == sorted(vals) and len(set(vals)) == 9
    # 轮心命中几何：中心 (56,56)，r=20；外环/边缘不算轮心。
    assert DIAL_CENTER == (56, 56) and DIAL_CENTER_HIT_RADIUS == 20
    assert dial_center_hit(56, 56) is True and dial_center_hit(56, 76) is True
    assert dial_center_hit(56, 36) is True and dial_center_hit(57, 54) is True
    assert dial_center_hit(56, 77) is False and dial_center_hit(76, 57) is False
    assert dial_center_hit(10, 10) is False and dial_center_hit(0, 0) is False
    # 指针随目标/值变化：给 front 换到 ISO（9 档，默认 12800 index 7）。
    assert hd.assign("front", "iso") is True
    row = hd.rows()[0]
    assert row["target_label"] == "ISO" and row["value"] == "12800" and row["index"] == 7 and row["count"] == 9
    assert row["angle"] == dial_angle(7, 9)


class _Lab:
    def __init__(self):
        self.opts = {}
    def config(self, **kw):
        self.opts.update(kw)


def _fake_app(tmp_path):
    from k3ii.ui.app import TkApp
    src = R.RealStatusSource(tmp_path / "x.png")
    app = TkApp.__new__(TkApp)
    app.screen = src
    app._param_labels = {k: _Lab() for k in PARAM_ORDER}
    app._dial_value_labels = {"front": _Lab(), "rear": _Lab()}
    app._dial_target_labels = {"front": _Lab(), "rear": _Lab()}
    app._dial_canvases = {}
    app._dial_drag = {}
    app.statuses = []
    app._set_status = lambda text, sticky=0.0: app.statuses.append(text)
    app.captures = []
    app.capture = lambda clean=True: app.captures.append(clean)
    app._refresh_param_labels()
    app._refresh_dial_labels()
    return app, src


def test_tkapp_dial_turn_target_wheel_reset_wiring_without_tk(tmp_path):
    app, src = _fake_app(tmp_path)
    assert app._dial_target_labels["front"].opts["text"] == "快门速度"
    assert app._dial_target_labels["rear"].opts["text"] == "光圈"
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    # 拨轮 − 按钮/调用：front -1 -> 1/8000；参数表同步为橙色；只有 front 变。
    assert app._turn_dial("front", -1) is True
    assert app._dial_value_labels["front"].opts["text"] == "1/8000"
    assert app._dial_value_labels["front"].opts["fg"] == "#ffd27f"
    assert app._param_labels["shutter"].opts["text"] == "1/8000"
    assert app._param_labels["shutter"].opts["fg"] == "#ffd27f"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert "宿主拨轮：前拨轮 → 快门速度 = 1/8000" in app.statuses[-1]
    assert "非固件参数" in app.statuses[-1]
    assert app.captures == [False]
    # 滚轮：delta>0 步进 +1；delta<0 步进 -1（front 回 1/4000，再回 1/8000）。
    assert app._on_dial_wheel("front", SimpleNamespace(delta=120)) is True
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._on_dial_wheel("front", SimpleNamespace(delta=-120)) is True
    assert app._dial_value_labels["front"].opts["text"] == "1/8000"
    # rear +1：F 5.6 -> F 8.0；前拨轮读数/目标标签不变。
    assert app._turn_dial("rear", 1) is True
    assert app._dial_value_labels["rear"].opts["text"] == "F 8.0"
    assert app._dial_value_labels["front"].opts["text"] == "1/8000"
    assert "宿主拨轮：后拨轮 → 光圈 = F 8.0" in app.statuses[-1]
    # target 循环 front：shutter → aperture；只改标签/不改屏幕、不 capture；rear 目标不变。
    ncap = len(app.captures)
    assert app._cycle_dial_target("front", 1) == "aperture"
    assert app._dial_target_labels["front"].opts["text"] == "光圈"
    assert app._dial_target_labels["rear"].opts["text"] == "光圈"
    assert "前拨轮 目标 → 光圈" in app.statuses[-1] and "仅改宿主指派" in app.statuses[-1]
    assert len(app.captures) == ncap
    # 现在两只拨轮都指向光圈：front +1 把光圈 F8.0→F11，两只读数同步显示 F 11。
    assert app._turn_dial("front", 1) is True
    assert app._dial_value_labels["front"].opts["text"] == "F 11"
    assert app._dial_value_labels["rear"].opts["text"] == "F 11"
    assert app._param_labels["aperture"].opts["text"] == "F 11"
    # 点轮心（重置 front 所控参数=光圈→F5.6）：不恢复 shutter（仍 1/8000）。
    assert app._reset_dial_value("front") is True
    assert app._dial_value_labels["front"].opts["text"] == "F 5.6"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert app._dial_value_labels["front"].opts["fg"] == "#ffffff"
    assert app._param_labels["shutter"].opts["text"] == "1/8000"
    assert src.host_params.changed_keys() == ("shutter",)
    ncap = len(app.captures)
    assert app._reset_dial_value("front") is False
    assert "已是手册示例值" in app.statuses[-1] and len(app.captures) == ncap
    # 拨轮目标恢复默认：front 回快门速度；rear 已是光圈保持不变。
    assert app._reset_dial_targets() is True
    assert app._dial_target_labels["front"].opts["text"] == "快门速度"
    assert "拨轮目标已恢复默认" in app.statuses[-1]
    assert app._reset_dial_targets() is False
    # 全部恢复：shutter 回 1/4000；两只拨轮读数回默认；标签颜色复位。
    assert app._reset_host_params() is True
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["front"].opts["fg"] == "#ffffff"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert "16 项" in app.statuses[-1] and "非固件参数" in app.statuses[-1]


def test_tkapp_dial_drag_center_hit_and_vertical_drag_without_tk(tmp_path):
    app, src = _fake_app(tmp_path)
    Y = 56
    # 横向拖动：每 16 px 一格；drag 事件不应触发轮心重置。
    app._dial_drag_start("front", SimpleNamespace(x=100, y=Y))
    app._dial_drag_move("front", SimpleNamespace(x=112, y=Y))     # dx=12 <16 → 不动
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    app._dial_drag_move("front", SimpleNamespace(x=124, y=Y))     # dx=24 → want=1 → +1 → 1/2000
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    app._dial_drag_move("front", SimpleNamespace(x=148, y=Y))     # dx=48 → want=3，delta=2 → 1/500
    assert app._dial_value_labels["front"].opts["text"] == "1/500"
    assert app._dial_drag_end("front", SimpleNamespace(x=148, y=Y)) is False
    assert app._dial_value_labels["front"].opts["text"] == "1/500"
    assert src.host_params.value("shutter") == "1/500"
    # 反向拖动：dx=-40 → want=-2（从 steps=0 起一步到位 delta=-2）→ 1/500 -2 档 = 1/2000。
    app._dial_drag_start("front", SimpleNamespace(x=200, y=Y))
    app._dial_drag_move("front", SimpleNamespace(x=160, y=Y))
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    app._dial_drag_end("front", SimpleNamespace(x=160, y=Y))
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    # 轻微移动（<4px）+ 落在轮心半径 (56,56) r=20 内 = 轮心点击 → 重置 front（shutter）为 1/4000。
    app._dial_drag_start("front", SimpleNamespace(x=56, y=56))
    app._dial_drag_end("front", SimpleNamespace(x=58, y=58))
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["front"].opts["fg"] == "#ffffff"
    assert "已把所控参数恢复手册示例" in app.statuses[-1]
    # 轮心点击 rear（aperture 先被 +1 改过）→ 重置回 F 5.6；front 值保持。
    assert app._turn_dial("rear", 1) is True
    assert app._dial_value_labels["rear"].opts["text"] == "F 8.0"
    app._dial_drag_start("rear", SimpleNamespace(x=56, y=56))
    app._dial_drag_end("rear", SimpleNamespace(x=56, y=56))
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert src.host_params.changed_keys() == ()
    # 外环点击不算轮心：front 改成 1/2000 后点 (10,10) 不重置（review m3）。
    assert app._turn_dial("front", 1) is True
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    app._dial_drag_start("front", SimpleNamespace(x=10, y=10))
    assert app._dial_drag_end("front", SimpleNamespace(x=10, y=10)) is False
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    # 在圆外但接近中心： (56,78) 距 22>20 → 不重置；dy 记 moved。
    app._dial_drag_start("front", SimpleNamespace(x=56, y=78))
    assert app._dial_drag_end("front", SimpleNamespace(x=56, y=78)) is False
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    # 纯纵向拖动：dx=0 无步进且 moved=True → 不重置。
    app._dial_drag_start("front", SimpleNamespace(x=56, y=30))
    app._dial_drag_move("front", SimpleNamespace(x=56, y=70))
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    assert app._dial_drag_end("front", SimpleNamespace(x=56, y=70)) is False
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    # 轮心内轻微抖动（总位移 <4px、无步进）仍视为点击 → 重置 front。
    app._dial_drag_start("front", SimpleNamespace(x=57, y=54))
    assert app._dial_drag_end("front", SimpleNamespace(x=58, y=56)) is True
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    # 无 drag start 的 end 也不崩。
    assert app._dial_drag_end("front", SimpleNamespace(x=56, y=56)) is False


def test_host_dials_mode_default_table_and_apply_mode_defaults():
    # E-Dial Programming 默认表（宿主简化）：8 个曝光模式，前后目标均来自手册默认列；M 绿键列未做。
    assert MODE_DIAL_DEFAULTS == {
        "P": {"front": "shutter", "rear": "aperture"},
        "Sv": {"front": None, "rear": "iso"},
        "Tv": {"front": "shutter", "rear": None},
        "Av": {"front": None, "rear": "aperture"},
        "TAv": {"front": "shutter", "rear": "aperture"},
        "M": {"front": "shutter", "rear": "aperture"},
        "B": {"front": None, "rear": "aperture"},
        "X": {"front": None, "rear": "aperture"},
    }
    from k3ii.ui.hostparams import PARAM_SPECS
    assert tuple(MODE_DIAL_DEFAULTS) == PARAM_SPECS["exposure_mode"]["values"]
    hp = HostParams()
    hd = HostDials(hp)
    # 默认 P 已是默认表 → apply_mode_defaults() 返回 False。
    assert hd.apply_mode_defaults() is False
    # 手动改坏后重套 P → True，回 shutter/aperture。
    assert hd.assign("front", "wb") is True and hd.assign("rear", "iso") is True
    assert hd.apply_mode_defaults() is True
    assert hd.target("front") == "shutter" and hd.target("rear") == "aperture"
    # Tv：前快门、后未指派；后拨轮转不动，前拨轮可改快门。
    assert hd.apply_mode_defaults("Tv") is True
    assert hd.target("front") == "shutter" and hd.target("rear") is None
    assert hd.target_label("rear") == "（未指派）" and hd.turn("rear", 1) is False
    assert hd.turn("front", -1) is True and hp.value("shutter") == "1/8000"
    assert hd.rows()[1]["value"] == "—" and hd.rows()[1]["changed"] is False
    # Sv：前未指派、后 ISO；用指定 mode 套用不依赖 hp 当前 exposure_mode。
    assert hd.apply_mode_defaults("Sv") is True
    assert hd.target("front") is None and hd.target("rear") == "iso"
    assert hd.apply_mode_defaults("Sv") is False
    assert hd.turn("front", 1) is False and hd.turn("rear", 1) is True
    assert hp.value("iso") == "25600" and hp.value("shutter") == "1/8000"
    # 传 None = 读 hp 当前 exposure_mode（默认 P）→ P 默认。
    assert hd.apply_mode_defaults("P") is True
    assert hd.apply_mode_defaults() is False
    assert hp.step("exposure_mode", 2) is True and hp.value("exposure_mode") == "Tv"
    assert hd.apply_mode_defaults() is True
    assert hd.target("front") == "shutter" and hd.target("rear") is None
    # 未知 mode 退回 DIAL_DEFAULTS（不崩）。
    assert hd.apply_mode_defaults("NOPE") is True
    assert hd.target("front") == "shutter" and hd.target("rear") == "aperture"


def test_realstatus_exposure_mode_auto_applies_e_dial_defaults(tmp_path):
    src = R.RealStatusSource(tmp_path / "x.png")
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") == "aperture"
    # P → Sv（+1）：自动套用 Sv 默认（前未指派、后 ISO）；changed/all 仍只算 exposure_mode。
    assert src.adjust_host_param("exposure_mode", 1) is True
    assert src.host_params.value("exposure_mode") == "Sv"
    assert src.host_dials.target("front") is None and src.host_dials.target("rear") == "iso"
    rows = src.host_dial_rows()
    assert rows[0]["target_label"] == "（未指派）" and rows[0]["value"] == "—"
    assert rows[1]["target_label"] == "ISO" and rows[1]["value"] == "12800"
    assert src.host_params.changed_keys() == ("exposure_mode",)
    assert src.capture()["info"]["host_dial_targets"] == {"front": None, "rear": "iso"}
    # Sv → Tv：前快门、后未指派；前拨轮转一格改快门；后拨轮 no-op。
    assert src.adjust_host_param("exposure_mode", 1) is True
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") is None
    assert src.turn_host_dial("front", -1) is True and src.host_params.value("shutter") == "1/8000"
    assert src.turn_host_dial("rear", 1) is False
    # 手动把后拨轮改到 iso 后，apply_host_dial_mode_defaults() 按当前 Tv 重套 → 后回未指派。
    assert src.cycle_host_dial_target("rear", 1) == "exposure_mode"   # None 循环到 exposure_mode
    assert src.apply_host_dial_mode_defaults() is True
    assert src.host_dials.target("rear") is None and src.host_dials.target("front") == "shutter"
    assert src.apply_host_dial_mode_defaults() is False
    # 自动生成：h 到 Av 时前未指派、后光圈；到 B/X 后光圈。
    assert src.adjust_host_param("exposure_mode", 1) is True        # Av
    assert src.host_params.value("exposure_mode") == "Av"
    assert src.host_dials.target("front") is None and src.host_dials.target("rear") == "aperture"
    assert src.adjust_host_param("exposure_mode", 2) is True        # TAv→M? Av idx3 +2 = M idx5
    assert src.host_params.value("exposure_mode") == "M"
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") == "aperture"
    assert src.adjust_host_param("exposure_mode", 1) is True        # B
    assert src.host_dials.target("front") is None and src.host_dials.target("rear") == "aperture"
    assert src.adjust_host_param("exposure_mode", 1) is True        # X
    assert src.host_dials.target("front") is None and src.host_dials.target("rear") == "aperture"
    assert src.adjust_host_param("exposure_mode", 1) is False       # X 是末项，不变；不重套
    assert src.host_params.value("exposure_mode") == "X"
    # 全部恢复：参数回 P，目标也回 P 默认；返回 True 后第二次 False。
    assert src.reset_host_params() is True
    assert src.host_params.value("exposure_mode") == "P" and src.host_params.changed_keys() == ()
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") == "aperture"
    assert src.reset_host_params() is False


def test_tkapp_e_dial_mode_defaults_button_and_param_sync_without_tk(tmp_path):
    app, src = _fake_app(tmp_path)
    # 参数台改曝光模式 P→Sv：自动套用 E-Dial 默认（前未指派、后 ISO），拨轮读数/目标标签刷新。
    assert app._step_param("exposure_mode", 1) is True
    assert app._dial_target_labels["front"].opts["text"] == "（未指派）"
    assert app._dial_value_labels["front"].opts["text"] == "—"
    assert app._dial_target_labels["rear"].opts["text"] == "ISO"
    assert app._dial_value_labels["rear"].opts["text"] == "12800"
    assert "宿主参数：曝光模式 = Sv" in app.statuses[-1]
    assert "拨轮目标已按本模式 E-Dial 默认表套用" in app.statuses[-1]
    # Sv→Tv：前快门 1/4000，后未指派。
    assert app._step_param("exposure_mode", 1) is True
    assert app._dial_target_labels["front"].opts["text"] == "快门速度"
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_target_labels["rear"].opts["text"] == "（未指派）"
    assert app._dial_value_labels["rear"].opts["text"] == "—"
    # 按钮 _apply_dial_mode_defaults：当前已是 Tv 默认 → False + 已是文案。
    assert app._apply_dial_mode_defaults() is False
    assert "拨轮目标已是 Tv 模式的 E-Dial 默认" in app.statuses[-1]
    # 手动把后拨轮目标改成下一个（None → exposure_mode），再点按钮 → 回 Tv 默认 None。
    assert app._cycle_dial_target("rear", 1) == "exposure_mode"
    assert app._dial_target_labels["rear"].opts["text"] == "曝光模式"
    assert app._apply_dial_mode_defaults() is True
    assert app._dial_target_labels["rear"].opts["text"] == "（未指派）"
    assert "已按 E-Dial 默认表（宿主简化）套用 Tv 模式" in app.statuses[-1]
    # 改到 Av：前未指派、后光圈。
    assert app._step_param("exposure_mode", 1) is True
    assert app._dial_target_labels["front"].opts["text"] == "（未指派）"
    assert app._dial_target_labels["rear"].opts["text"] == "光圈"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    # 转动后拨轮有效（光圈 F8.0），前拨轮 no-op。
    assert app._turn_dial("rear", 1) is True and app._dial_value_labels["rear"].opts["text"] == "F 8.0"
    assert app._turn_dial("front", 1) is False
    # 全部恢复：回 P，拨轮目标前快门/后光圈，读数 1/4000 / F 5.6。
    assert app._reset_host_params() is True
    assert app._dial_target_labels["front"].opts["text"] == "快门速度"
    assert app._dial_target_labels["rear"].opts["text"] == "光圈"
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert src.host_params.value("exposure_mode") == "P"


def test_host_dial_target_exposure_mode_applies_defaults_on_turn():
    """review M1：拨轮目标若指向 exposure_mode，转动改模式后也按 E-Dial 默认表重套目标。"""
    hp = HostParams()
    hd = HostDials(hp)
    assert hd.assign("front", "exposure_mode") is True
    assert hd.target("front") == "exposure_mode" and hd.target("rear") == "aperture"
    # P -> Sv：front(原 exposure_mode) 变为 Sv 默认的未指派；rear 自动变 ISO。
    assert hd.turn("front", 1) is True
    assert hp.value("exposure_mode") == "Sv"
    assert hd.target("front") is None and hd.target("rear") == "iso"
    assert hd.rows()[0]["target_label"] == "（未指派）" and hd.rows()[1]["target_label"] == "ISO"
    assert hd.turn("front", 1) is False and hp.value("exposure_mode") == "Sv"
    # rear 指向 exposure_mode：Sv -> Tv，front 套为快门、rear 变为未指派。
    assert hd.assign("rear", "exposure_mode") is True
    assert hd.turn("rear", 1) is True and hp.value("exposure_mode") == "Tv"
    assert hd.target("front") == "shutter" and hd.target("rear") is None
    # front 再指向 exposure_mode：Tv +5 -> X（末项）；changed 后套 X 默认（front None, rear aperture）。
    assert hd.assign("front", "exposure_mode") is True
    assert hd.turn("front", 5) is True and hp.value("exposure_mode") == "X"
    assert hd.target("front") is None and hd.target("rear") == "aperture"
    # 端点上不 changed → 不重套、不改变目标。
    assert hd.assign("front", "shutter") is True
    assert hd.assign("rear", "exposure_mode") is True
    assert hd.turn("rear", 1) is False and hp.value("exposure_mode") == "X"
    assert hd.target("front") == "shutter" and hd.target("rear") == "exposure_mode"


def test_realstatus_turn_dial_on_exposure_mode_and_reset_hooks(tmp_path):
    """review M1/m1/m2 的 RealStatusSource 路径：拨轮改模式、单键重置模式、仅目标复位。"""
    src = R.RealStatusSource(tmp_path / "x.png")
    assert src.assign_host_dial("front", "exposure_mode") is True
    assert src.turn_host_dial("front", 1) is True           # P -> Sv
    assert src.host_params.value("exposure_mode") == "Sv"
    assert src.host_dials.target("front") is None and src.host_dials.target("rear") == "iso"
    assert src.capture()["info"]["host_dial_targets"] == {"front": None, "rear": "iso"}
    # 用参数台/单键改到 Tv 后，reset_host_param('exposure_mode') 回 P 并把目标也回 P 默认（m1）。
    assert src.assign_host_dial("front", "shutter") is True
    assert src.adjust_host_param("exposure_mode", 1) is True   # Sv -> Tv
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") is None
    assert src.reset_host_param("exposure_mode") is True
    assert src.host_params.value("exposure_mode") == "P" and src.host_params.changed_keys() == ()
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") == "aperture"
    assert src.reset_host_param("exposure_mode") is False
    # 仅目标被改、参数全默认：reset_host_params 返回 True 并把目标复位（m2）。
    assert src.cycle_host_dial_target("front", 1) == "aperture"
    assert src.host_dials.target("front") == "aperture" and src.host_params.changed_keys() == ()
    assert src.reset_host_params() is True
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") == "aperture"
    assert src.reset_host_params() is False

