# -*- coding: utf-8 -*-
"""真机显示（路线 A：按官方手册版式复刻的 K-3 II 状态屏）单测 —— 2026-12-16。"""

import pathlib


def test_status_screen_renders_manual_example_values(tmp_path):
    from k3ii.ui.realscreen import RealStatusSource, W, H
    src = RealStatusSource(tmp_path / "rs.png")
    cap = src.capture()
    assert cap["kind"] == "image"
    assert pathlib.Path(cap["path"]).exists()
    assert tuple(cap["size"]) == (W, H) == (480, 320)
    assert src.page == "status"
    assert "手册" in src.caption and "宿主绘制" in src.caption
    assert "非固件像素" in src.caption
    # 手册 p.12 示例数值标记为示意，不当成机内状态
    assert cap["info"]["example_values"] is True


def test_disp_toggles_status_and_control_panel(tmp_path):
    from k3ii.ui.realscreen import RealStatusSource, CAPTION_PANEL
    src = RealStatusSource(tmp_path / "rs.png")
    assert src.handle_key("KEY8F") is True          # DISP
    assert src.page == "panel"
    cap = src.capture()
    assert cap["info"]["page"] == "panel"
    assert src.caption == CAPTION_PANEL and "控制面板" in src.caption
    assert src.handle_key("KEY8F") is True
    assert src.page == "status"
    # 别的键（AF/S1/S2/MENU/KEY91）在这个复刻界面里不改页
    for k in ("AF", "S1", "S2", "KEY90", "KEY91"):
        assert src.handle_key(k) is False


def test_realscreen_does_not_touch_machine():
    """纯 PIL 画图：源码不 import 固件/unicorn，不碰 Cpu（零补丁基线）。"""
    src = pathlib.Path(__file__).resolve().parents[1] / "k3ii" / "ui" / "realscreen.py"
    text = src.read_text(encoding="utf-8")
    assert "unicorn" not in text and "machine" not in text.split("\"\"\"")[2].split("class RealStatusSource")[0]
    # 复刻来源与诚实边界必须写在模块里
    assert "官方" in text and "手册" in text and "宿主绘制" in text


def test_run_ui_has_realscreen_flag():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "run_ui.py").read_text(encoding="utf-8")
    assert "--realscreen" in text
    assert "RealStatusSource" in text
    assert "screen_box = (480, 320) if args.realscreen" in text


def test_manual_field_counts():
    from k3ii.ui.realscreen import STATUS_ITEMS, PANEL_ITEMS
    assert len(STATUS_ITEMS) == 26
    assert len(PANEL_ITEMS) == 28
