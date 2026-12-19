# -*- coding: utf-8 -*-
"""v34.0：realscreen 宿主演示菜单（渲染/状态机/帮助）测试。"""

from PIL import Image
import pytest

from k3ii.ui.hostmenu import NOTICE_ENTER_OTHER, NOTICE_RAW_ONLY, ROOT_LAYER, SUBMENU_LAYER, root_values, submenu_values
from k3ii.ui.hostparams import HostParams
from k3ii.ui.realscreen import (CAPTION, CAPTION_LIVEVIEW, CAPTION_MENU, CAPTION_PANEL_C, CAPTION_SELECT,
                                RealStatusSource, render_menu)


def test_render_menu_root_submenu_pixels_and_validation():
    im = render_menu()
    assert im.size == (480, 320) and im.mode == "RGB" and im.getbbox() is not None
    base = im.tobytes()
    # 选中行/值/提示/子菜层/子项 任一变化都必须改变像素。
    assert render_menu(root_selected=1).tobytes() != base
    assert render_menu(root_values={"card": "2"}).tobytes() != base
    assert render_menu(notice=NOTICE_ENTER_OTHER).tobytes() != base
    sub = render_menu(layer=SUBMENU_LAYER, sub_selected=1)
    assert sub.size == (480, 320) and sub.tobytes() != base
    assert render_menu(layer=SUBMENU_LAYER, sub_selected=2).tobytes() != sub.tobytes()
    assert render_menu(layer=SUBMENU_LAYER, sub_selected=1,
                       sub_values=["JPEG", "14M", "BETTER", "PEF"]).tobytes() != sub.tobytes()
    assert render_menu(layer=SUBMENU_LAYER, notice=NOTICE_RAW_ONLY).tobytes() != sub.tobytes()
    # 越界选中取模；非法层/值表长度报错（不画半截）。
    assert render_menu(root_selected=7).tobytes() == render_menu(root_selected=1).tobytes()
    with pytest.raises(ValueError):
        render_menu(layer="nope")
    with pytest.raises(ValueError):
        render_menu(layer=SUBMENU_LAYER, sub_values=["RAW"])
    # 默认（root, index 0）是 PNG 可保存的 RGB；子菜单默认值 = HostParams 默认映射 + PEF。
    assert submenu_values(HostParams()) == ["RAW", "24M", "BEST", "PEF"]
    assert root_values(None)["pixel_shift"] == "OFF"


def test_menu_enters_from_allowed_pages_and_restores_origin_state(tmp_path):
    src = RealStatusSource(tmp_path / "x.png")
    src.capture()
    status_png = (tmp_path / "x.png").read_bytes()
    # status → menu → status：caption/像素恢复，MENU 页 caption 明确宿主演示/手册 p.19/非真机菜单树。
    assert src.handle_key("KEY90") is True and src.page == "menu"
    assert src.caption == CAPTION_MENU
    for tok in ("宿主演示菜单", "印刷 p.19", "PDF p.21", "宿主绘制", "非固件像素", "非真机菜单树"):
        assert tok in src.caption, tok
    assert src.handle_key("KEY90") is True and src.page == "status" and src.caption == CAPTION
    src.capture()
    assert (tmp_path / "x.png").read_bytes() == status_png
    # panel C 变体：进出菜单保留 C 变体。
    assert src.handle_key("KEY8F") is True and src.page == "panel" and src.panel_variant == "A"
    assert src.handle_key("4WL") is True and src.panel_variant == "C"
    assert src.handle_key("KEY90") is True and src.page == "menu"
    assert src.handle_key("KEY90") is True and src.page == "panel" and src.panel_variant == "C"
    assert src.caption == CAPTION_PANEL_C
    # select / liveview：进入菜单再退出回原页。
    assert src.handle_key("KEY8F") is True and src.page == "select"
    assert src.handle_key("KEY90") is True and src.page == "menu"
    assert src.handle_key("KEY90") is True and src.page == "select" and src.caption == CAPTION_SELECT
    assert src.handle_key("KEY8F") is True and src.page == "status"
    assert src.handle_key("LIVE") is True and src.page == "liveview"
    assert src.handle_key("KEY90") is True and src.page == "menu"
    assert src.handle_key("KEY90") is True and src.page == "liveview" and src.caption == CAPTION_LIVEVIEW
    assert src.handle_key("LIVE") is True and src.page == "status"
    # Playback 组 P1 不接 MENU：不换页（仍为 pb_std）。
    assert src.handle_key("PLAY") is True and src.page == "pb_std"
    assert src.handle_key("KEY90") is False and src.page == "pb_std"


def test_menu_root_navigation_other_keys_ignored_and_non_subpage_notice(tmp_path):
    src = RealStatusSource(tmp_path / "x.png")
    assert src.handle_key("KEY90") is True
    info = src.capture()["info"]
    assert info["page"] == "menu" and info["menu_kind"] == "host_demo_menu"
    assert info["menu_layer"] == ROOT_LAYER and info["root_selected"] == 0 and info["root_item"] == "card"
    assert info["sub_item"] is None and info["notice"] == "" and info["example_values"] is True
    assert "p.19" in info["source"] and "p.21" in info["source"]
    assert "not the full manual menu table" in info["menu_scope"] and "not the real menu tree" in info["menu_scope"]
    assert info["root_values"] == root_values(src.host_params)
    assert info["submenu_values"] == submenu_values(src.host_params)
    # 菜单页：DISP/LIVE/PLAY/AF/S1/S2/KEY91 不动作；root 的 4WL/4WR 不切页签（P1）；4WOK=别的键不动。
    for k in ("KEY8F", "LIVE", "PLAY", "AF", "S1", "S2", "KEY91", "4WL", "4WR"):
        assert src.handle_key(k) is False and src.page == "menu" and src.caption == CAPTION_MENU, k
    # root 4WOK 在非子页条目：提示（重画）但仍在 root。
    assert src.handle_key("4WOK") is True and src.page == "menu" and src._menu.layer == ROOT_LAYER
    assert src._menu.notice == NOTICE_ENTER_OTHER
    info = src.capture()["info"]
    assert info["notice"] == NOTICE_ENTER_OTHER and info["root_selected"] == 0
    # 4WU/4WD 循环 6 项并清提示；capture info 随选中变化。
    assert src.handle_key("4WD") is True and src.capture()["info"]["root_selected"] == 1
    assert src.capture()["info"]["notice"] == "" and src._menu.notice == ""
    assert src.handle_key("4WD") is True and src.capture()["info"]["root_item"] == "af_assist"
    assert src.handle_key("4WD") is True and src.capture()["info"]["root_item"] == "digital_filter"
    assert src.handle_key("4WU") is True and src.capture()["info"]["root_item"] == "af_assist"
    assert src.handle_key("4WU") is True and src.capture()["info"]["root_item"] == "capture"
    assert src.handle_key("4WU") is True and src.capture()["info"]["root_item"] == "card"
    assert src.handle_key("4WU") is True and src.capture()["info"]["root_item"] == "pixel_shift"
    assert src.handle_key("4WD") is True and src.capture()["info"]["root_item"] == "card"


def test_menu_submenu_adjusts_host_params_confirm_cancel(tmp_path):
    src = RealStatusSource(tmp_path / "x.png")
    hp = src.host_params
    assert src.handle_key("KEY90") is True and src.handle_key("4WD") is True
    assert src.handle_key("4WOK") is True and src._menu.layer == SUBMENU_LAYER
    info = src.capture()["info"]
    assert info["menu_layer"] == SUBMENU_LAYER and info["root_selected"] == 1 and info["sub_selected"] == 0
    assert info["sub_item"] == "format" and info["submenu_values"] == ["RAW", "24M", "BEST", "PEF"]
    # 子层 4WU/4WD 4 项循环；4WL/4WR root 不动作已在上一测试钉住。
    assert src.handle_key("4WU") is True and src.capture()["info"]["sub_item"] == "raw_format"
    assert src.handle_key("4WD") is True and src.capture()["info"]["sub_item"] == "format"
    # File Format: RAW -> JPEG（host_params.step）→ capture 值表/notice/overrides 同步。
    assert src.handle_key("4WR") is True and hp.value("format") == "JPEG"
    info = src.capture()["info"]
    assert info["submenu_values"][0] == "JPEG" and info["notice"] == "File Format: JPEG"
    assert "format" in info["host_param_overrides"] and info["root_values"]["capture"] == "JPEG 24M"
    assert src.handle_key("4WL") is True and hp.value("format") == "RAW"
    # JPEG Recorded Pixels: 24M -> 14M（4WL 再回）
    assert src.handle_key("4WD") is True and src.capture()["info"]["sub_item"] == "jpeg_pixels"
    assert src.handle_key("4WR") is True and hp.value("jpeg_pixels") == "14M"
    info = src.capture()["info"]
    assert info["submenu_values"] == ["RAW", "14M", "BEST", "PEF"]
    assert info["notice"] == "JPEG Recorded Pixels: 14M" and info["root_values"]["capture"] == "RAW 14M"
    assert src.handle_key("4WL") is True and hp.value("jpeg_pixels") == "24M"
    # JPEG Quality: BEST -> BETTER；再选 RAW File Format：仅提示、不改值、仍可 4WOK 确认。
    assert src.handle_key("4WD") is True and src.capture()["info"]["sub_item"] == "jpeg_quality"
    assert src.handle_key("4WR") is True and hp.value("jpeg_quality") == "BETTER"
    assert src.handle_key("4WD") is True and src.capture()["info"]["sub_item"] == "raw_format"
    before = submenu_values(hp)
    assert src.handle_key("4WR") is True and hp.value("format") == "RAW" and submenu_values(hp) == before
    info = src.capture()["info"]
    assert info["notice"] == NOTICE_RAW_ONLY and info["submenu_values"] == before
    # 4WOK 确认 → 回 root + confirmed 提示（保持 root 选中 Image Capture Settings）。
    assert src.handle_key("4WOK") is True and src._menu.layer == ROOT_LAYER
    info = src.capture()["info"]
    assert info["menu_layer"] == ROOT_LAYER and info["root_selected"] == 1
    assert "confirmed" in info["notice"] and "RAW File Format" in info["notice"]
    assert info["sub_item"] is None
    # 再进子菜单：sub_index 复位 0、旧 notice 清掉。
    assert src.handle_key("4WOK") is True and src._menu.layer == SUBMENU_LAYER
    assert src.capture()["info"]["sub_selected"] == 0 and src.capture()["info"]["notice"] == ""
    # 子菜单 MENU：取消回 root（不退出菜单页）；再 MENU 退出回 status；HostParams 改动保留。
    assert src.handle_key("KEY90") is True and src.page == "menu" and src._menu.layer == ROOT_LAYER
    assert src.capture()["info"]["notice"] == ""
    assert src.handle_key("KEY90") is True and src.page == "status" and src.caption == CAPTION
    assert hp.value("format") == "RAW" and hp.value("jpeg_pixels") == "24M" and hp.value("jpeg_quality") == "BETTER"
    # 菜单改动是宿主参数：重绘 status/panel 也沿用同一 HostParams（非固件、changed-only）。
    info = src.capture()["info"]
    assert info["host_params"]["jpeg_quality"] == "BETTER"
    assert "jpeg_quality" in info["host_param_overrides"]


def test_menu_help_context_and_legend_describe_host_menu(tmp_path):
    src = RealStatusSource(tmp_path / "x.png")
    # 非菜单页帮助也提到 MENU 入口；旧“MENU 无页面动作”不再出现。
    title, body = src.key_help_text()
    assert "Status Screen" in title and "MENU → 宿主演示菜单" in body
    assert "4WU 上" in body and "4WD 下" in body
    assert "MENU（KEY90）：在 Status / Control Panel / selection / Live View 页进入宿主演示菜单" in body
    assert "MENU 仅固件键" not in body and "MENU 仅固件" not in body
    assert "4WU 上 / 4WD 下：宿主演示菜单页选条目/子项" in body
    assert "4WOK：Menu 根页进 Image Capture Settings 子菜单/子菜单确认" in body
    # 根页帮助
    assert src.handle_key("KEY90") is True
    title, body = src.key_help_text()
    assert "Menu（宿主演示菜单）" in title and "6 项示例" in body and "非真机菜单树" in body
    assert "4WU/4WD 选条目" in body and "4WL/4WR 暂不切页签（P1）" in body
    # 子菜单帮助
    src.handle_key("4WD"); src.handle_key("4WOK")
    title, body = src.key_help_text()
    assert "Image Capture Settings 子菜单" in title and "4WL/4WR 改值" in body
    assert "File Format / JPEG Recorded Pixels / JPEG Quality 接宿主参数" in body and "RAW File Format 仅 PEF 示例" in body
    assert "4WOK 确认回根页；MENU 取消回根页" in body


def test_menu_source_render_file_and_info_roundtrip(tmp_path):
    src = RealStatusSource(tmp_path / "x.png")
    src.handle_key("KEY90")

    cap = src.capture()
    assert cap["kind"] == "image" and cap["path"] == str(tmp_path / "x.png")
    im = Image.open(tmp_path / "x.png")
    assert im.size == (480, 320) and im.mode == "RGB"
    assert cap["size"] == im.size
    root_bytes = (tmp_path / "x.png").read_bytes()
    src.handle_key("4WD"); src.handle_key("4WOK"); src.capture()
    sub_bytes = (tmp_path / "x.png").read_bytes()
    assert sub_bytes != root_bytes
    assert src.capture()["info"]["menu_layer"] == SUBMENU_LAYER
