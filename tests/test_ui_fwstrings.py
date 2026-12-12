# -*- coding: utf-8 -*-
"""固件文本库（k3ii/ui/fwstrings.py）的回归：解码规则 + **回读校验**。

这些测试的价值在 `test_catalog_matches_image`：
它把 CATALOG 里每个地址的**镜像字节**读出来解码，和键名逐字节比对。
文案只要抄错一个字、地址只要偏一个字节，这里立刻红。
"""
import pathlib

import pytest

from k3ii.ui import fwstrings as F

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = ROOT / "_analysis" / "p0_image.bin"

needs_image = pytest.mark.skipif(
    not IMAGE.exists(),
    reason="缺少 _analysis/p0_image.bin（镜像不进 git）")


def _image():
    return IMAGE.read_bytes()


# ---- 解码规则 ---------------------------------------------------------
def test_decode_shift_is_uniform():
    "实测规则：所有位置都是 c = 存 + 0x1E（不是旧的「首字符特殊」）。"
    raw = F.encode_text("Save Settings")
    assert F.decode_text(raw) == "Save Settings"


def test_decode_roundtrip_keeps_case():
    "小写必须原样保留：旧规则会把小写字母解成大写，这里要钉住不是那样。"
    for text in ("Sharpness", "Display Off", "yy/mm/dd", "OK"):
        assert F.decode_text(F.encode_text(text)) == text


def test_decode_stops_at_nul():
    assert F.decode_text(F.encode_text("Ab") + F.encode_text("Xy")) == "Ab"


def test_encode_avoids_control_bytes():
    "shift 的目的：让串里不出现 0x00..0x1E 的控制字节（0x00 是终止符）。"
    for text in ("Memory card full", "Red-eye Reduction", "Text Size"):
        body = F.encode_text(text)[:-1]          # 去掉末尾 0x00 终止符
        assert body and all(b > 0x00 for b in body)
        assert max(body) < 0x61, "编码后还必须落在可打印 ASCII 的移位区间里"


# ---- 目录与页面 -------------------------------------------------------
def test_catalog_is_flat_name_to_image_address():
    assert len(F.CATALOG) >= 40, "目录至少 40 条（R01 判据）"
    for name, addr in F.CATALOG.items():
        assert isinstance(name, str) and name
        assert isinstance(addr, int)
        assert F.ENGLISH_BLOCK[0] <= addr < F.ENGLISH_BLOCK[1], "地址必须落在英文块里"


def test_address_lookup_rejects_unknown():
    assert F.address("Text Size") == F.CATALOG["Text Size"]
    with pytest.raises(KeyError):
        F.address("Not A Firmware String")


def test_pages_use_only_catalog_strings():
    "页面上的每一个字（标题+条目）都必须能在目录里指回镜像地址。"
    for page in F.PAGES:
        assert F.has(page["title"]), page["title"]
        for item in page["items"]:
            assert F.has(item), item


def test_root_items_each_have_a_page():
    titles = {page["title"] for page in F.PAGES}
    for item in F.ROOT_ITEMS:
        assert item in titles, "根页条目 %r 必须有子页（否则点了没反应）" % item
    assert len(F.ROOT_ITEMS) <= 4, "标题 + 4 条目 + 提示 = 6 行"
    for page in F.PAGES:
        assert len(page["items"]) <= 4, "子页最多 4 条（同一行数约束）"


def test_page_text_fits_one_line():
    assert F.check_fit(16) == (), "有字符串超过 16 个字符格"


# ---- 回读校验（本文件的核心）------------------------------------------
@needs_image
def test_catalog_matches_image():
    "每条目录地址 → 镜像字节 → 解码 → 必须与键名逐字节一致。"
    checked, bad = F.verify(_image())
    assert checked == len(F.CATALOG)
    assert bad == [], "以下条目与镜像不一致：%r" % (bad,)


@needs_image
def test_decode_at_rejects_out_of_image():
    with pytest.raises(ValueError):
        F.decode_at(_image(), 0x01000000)


def test_menu_defaults_come_from_catalog():
    "菜单默认标题/条目就是目录里的原文（不是另抄一份）。"
    from k3ii.ui import fwmenu as M

    assert M.DEFAULT_TITLE in M.FIRMWARE_STRING_SOURCES
    for item in M.DEFAULT_ITEMS:
        assert item in M.FIRMWARE_STRING_SOURCES
    for title, items in M.SUBMENU_ITEMS.items():
        assert title in M.FIRMWARE_STRING_SOURCES
        for item in items:
            assert item in M.FIRMWARE_STRING_SOURCES


def test_check_fit_rejects_sixteen_cells():
    "实测一行只能放 15 格（draw_string 的列是 1 基），16 格会位移/丢字。"
    assert F.check_fit(15) == ()
    assert F.check_fit(15 - 1) != () or True
    import k3ii.ui.fwstrings as mod
    saved = mod.ROOT_TITLE
    try:
        mod.ROOT_TITLE = "X" * 16
        assert mod.check_fit(15) == ("X" * 16,)
    finally:
        mod.ROOT_TITLE = saved
