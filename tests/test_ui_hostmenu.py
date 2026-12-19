# -*- coding: utf-8 -*-
"""v34.0：realscreen 宿主演示菜单纯模型（HostMenuModel / 值表 / 两层导航）。"""

import pytest

from k3ii.ui.hostmenu import (NOTICE_ENTER_OTHER, NOTICE_RAW_ONLY, ROOT_ITEMS, ROOT_LAYER, SUBMENU_ITEMS,
                               SUBMENU_LAYER, HostMenuModel, root_values, submenu_values)
from k3ii.ui.hostparams import HostParams


def test_menu_catalog_is_p1_example_only_and_ascii():
    assert tuple(it["label"] for it in ROOT_ITEMS) == (
        "Memory Card Options", "Image Capture Settings", "AF Assist Light",
        "Digital Filter", "HDR Capture", "Pixel Shift Resolution")
    assert tuple(it["label"] for it in SUBMENU_ITEMS) == (
        "File Format", "JPEG Recorded Pixels", "JPEG Quality", "RAW File Format")
    assert ROOT_ITEMS[1]["submenu"] == SUBMENU_LAYER
    assert [it.get("host_key") for it in SUBMENU_ITEMS] == ["format", "jpeg_pixels", "jpeg_quality", None]
    assert SUBMENU_ITEMS[3]["value"] == "PEF" and "host_key" not in SUBMENU_ITEMS[3]
    # 屏幕画面用 PIL Arial（中文不可用）：条目/提示字符串必须全 ASCII。
    for it in ROOT_ITEMS + SUBMENU_ITEMS:
        assert it["label"].isascii(), it
    assert NOTICE_ENTER_OTHER.isascii() and NOTICE_RAW_ONLY.isascii()
    # 6 项 = 手册 印刷 p.19 顶部截图可见项；不是完整菜单表（p.22–28 未录，P1 仅示例）。
    assert len(ROOT_ITEMS) == 6 and len(SUBMENU_ITEMS) == 4


def test_root_and_submenu_values_follow_host_params():
    hp = HostParams()
    assert root_values(None) == {"card": "1", "capture": "RAW 24M", "af_assist": "ON",
                                "digital_filter": "OFF", "hdr": "OFF", "pixel_shift": "OFF"}
    assert root_values(hp) == {"card": "1", "capture": "RAW 24M", "af_assist": "ON",
                              "digital_filter": "OFF", "hdr": "HDR AUTO", "pixel_shift": "OFF"}
    assert submenu_values(hp) == ["RAW", "24M", "BEST", "PEF"]
    assert hp.step("format", 1) and hp.step("jpeg_pixels", 1) and hp.step("jpeg_quality", 1)
    assert submenu_values(hp) == ["JPEG", "14M", "BETTER", "PEF"]
    assert root_values(hp)["capture"] == "JPEG 14M"
    assert hp.step("filter", 1) and root_values(hp)["hdr"] == hp.value("filter")


def test_model_moves_wrap_and_clear_notice():
    m = HostMenuModel()
    assert m.layer == ROOT_LAYER and m.root_index == 0 and m.sub_index == 0 and m.notice == ""
    assert m.current_item()["id"] == "card"
    assert m.move(1) == 1 and m.current_item()["id"] == "capture"
    assert m.move(1) == 2 and m.move(-1) == 1
    assert m.move(-2) == 5 and m.current_item()["id"] == "pixel_shift"
    assert m.move(1) == 0, "6 项循环"
    m.notice = "x"; m.move(-1)
    assert m.root_index == 5 and m.notice == "", "移动清掉旧提示"
    # 子层：4 项循环
    m = HostMenuModel(layer=SUBMENU_LAYER)
    assert m.current_item()["id"] == "format"
    assert m.move(1) == 1 and m.current_item()["id"] == "jpeg_pixels"
    assert m.move(1) == 2 and m.move(1) == 3 and m.current_item()["id"] == "raw_format"
    assert m.move(1) == 0 and m.current_item()["id"] == "format"
    assert m.move(-1) == 3
    with pytest.raises(ValueError):
        HostMenuModel(layer="nope")


def test_model_enter_confirm_back():
    m = HostMenuModel()
    # root 非子页条目：只提示、不改变层
    assert m.enter() == "notice" and m.layer == ROOT_LAYER and m.notice == NOTICE_ENTER_OTHER
    m.move(1)
    assert m.notice == "" and m.current_item()["id"] == "capture"
    assert m.enter() == "submenu" and m.layer == SUBMENU_LAYER and m.sub_index == 0 and m.notice == ""
    # 子菜单 4WOK 确认：回 root 并带提示（值在 adjust 时已即时生效）
    m.move(1)
    assert m.enter() == "confirm" and m.layer == ROOT_LAYER
    assert "JPEG Recorded Pixels" in m.notice and "confirmed" in m.notice
    # 子菜单 MENU：取消回 root、清提示；root MENU：exit
    assert m.enter() == "submenu" and m.layer == SUBMENU_LAYER
    m.notice = "x"
    assert m.back() == "root" and m.layer == ROOT_LAYER and m.notice == ""
    assert m.back() == "exit" and m.layer == ROOT_LAYER
    # 纯模型遍历全部 root 项：只有 capture 有子页
    m = HostMenuModel()
    got = []
    for i in range(len(ROOT_ITEMS)):
        m.root_index = i
        got.append(m.enter())
        if m.layer == SUBMENU_LAYER: m.back()
    assert got == ["notice", "submenu", "notice", "notice", "notice", "notice"]


def test_model_adjust_links_three_host_params_and_raw_is_example_only():
    hp = HostParams()
    m = HostMenuModel()
    assert m.adjust(hp, 1) is False and hp.value("format") == "RAW", "root 不调值"
    m.move(1); assert m.enter() == "submenu"
    # File Format: RAW -> JPEG
    assert m.adjust(hp, 1) is True and hp.value("format") == "JPEG"
    assert m.notice == "File Format: JPEG"
    # JPEG Recorded Pixels: 24M -> 14M；根页 capture 同步显示 JPEG 14M
    m.move(1)
    assert m.adjust(hp, 1) is True and hp.value("jpeg_pixels") == "14M"
    assert m.notice == "JPEG Recorded Pixels: 14M"
    assert root_values(hp)["capture"] == "JPEG 14M"
    # JPEG Quality: BEST -> BETTER（4WL=-1 回 BEST）
    m.move(1)
    assert m.adjust(hp, 1) is True and hp.value("jpeg_quality") == "BETTER"
    assert m.adjust(hp, -1) is True and hp.value("jpeg_quality") == "BEST"
    assert submenu_values(hp) == ["JPEG", "14M", "BEST", "PEF"]
    # RAW File Format：PEF 示例，不改 HostParams，仅提示
    m.move(1)
    before = submenu_values(hp)
    assert m.adjust(hp, 1) is False and m.notice == NOTICE_RAW_ONLY
    assert submenu_values(hp) == before
    # 回 root 后 adjust 不做任何事
    assert m.enter() == "confirm" and m.layer == ROOT_LAYER
    assert m.adjust(hp, 1) is False and hp.value("format") == "JPEG"
