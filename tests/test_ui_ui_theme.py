# -*- coding: utf-8 -*-
"""v26.0：宿主 UI 配色主题（纯数据/纯映射；不建 Tk）。"""

import re

import pytest

from k3ii.ui.ui_theme import (DEFAULT_UI_THEME, ORIGIN_TOKENS, PALETTES, UI_THEME_LABELS,
                              UI_THEMES, next_ui_theme, normalize_ui_theme, palette_for,
                              remap_color, theme_color_map, ui_theme_label)


def test_theme_catalog_palettes_origin_identity_and_tokens():
    assert UI_THEMES == ("origin", "daylight", "nordic", "midnight", "forest")
    assert DEFAULT_UI_THEME == "origin"
    assert set(UI_THEME_LABELS) == set(UI_THEMES)
    assert UI_THEME_LABELS["origin"].startswith("origin") and "默认" in UI_THEME_LABELS["origin"]
    assert UI_THEME_LABELS["daylight"].startswith("daylight") and "浅色" in UI_THEME_LABELS["daylight"]
    assert UI_THEME_LABELS["nordic"].startswith("nordic") and "浅色" in UI_THEME_LABELS["nordic"]
    assert UI_THEME_LABELS["midnight"].startswith("midnight") and "深" in UI_THEME_LABELS["midnight"]
    assert UI_THEME_LABELS["forest"].startswith("forest") and "森绿" in UI_THEME_LABELS["forest"]
    # origin 是全部颜色字面量的恒等映射；PALETTES 全部 token 齐全且 hex 合法唯一。
    assert palette_for("origin") == ORIGIN_TOKENS == PALETTES["origin"]
    assert len(set(ORIGIN_TOKENS.values())) == len(ORIGIN_TOKENS) == 23
    assert len(ORIGIN_TOKENS) == 23
    for theme in UI_THEMES:
        pal = palette_for(theme)
        assert set(pal) == set(ORIGIN_TOKENS), theme
        for tok, val in pal.items():
            assert isinstance(val, str) and re.fullmatch(r"#[0-9a-f]{6}", val), (theme, tok, val)
        # 浅色/深色主题不能与 origin 相同（至少多数 token 改变）
        if theme != "origin":
            assert sum(1 for t in ORIGIN_TOKENS if pal[t] != ORIGIN_TOKENS[t]) >= 20, theme
        # 主题内 token hex 唯一（避免旧→新映射歧义，除 origin 可能没有重复）
        assert len(set(pal.values())) == len(pal), theme
    # 取到的是副本：改它不污染全局。
    c = palette_for("daylight"); c["bg"] = "#123456"
    assert PALETTES["daylight"]["bg"] != "#123456"


def test_normalize_next_and_labels():
    assert normalize_ui_theme(" Daylight ") == "daylight"
    assert normalize_ui_theme("MIDNIGHT") == "midnight"
    assert normalize_ui_theme("origin") == "origin"
    assert normalize_ui_theme(None) == "origin"
    with pytest.raises(ValueError):
        normalize_ui_theme("neon")
    with pytest.raises(ValueError):
        palette_for("")
    assert next_ui_theme("origin") == "daylight"
    assert next_ui_theme("daylight") == "nordic"
    assert next_ui_theme("nordic") == "midnight"
    assert next_ui_theme("midnight") == "forest"
    assert next_ui_theme("forest") == "origin"
    assert next_ui_theme("origin", -1) == "forest"
    assert next_ui_theme("nordic", 6) == "midnight"     # 2+6=8 mod 5 = 3
    assert next_ui_theme("nordic", 5) == "nordic"
    assert next_ui_theme("nordic", 2) == "forest" == next_ui_theme("nordic", 7)
    assert ui_theme_label("origin") == UI_THEME_LABELS["origin"]
    with pytest.raises(ValueError):
        next_ui_theme("nope")


def test_color_maps_and_remap_pure():
    ident = theme_color_map("origin", "origin")
    assert ident == {v: v for v in ORIGIN_TOKENS.values()}
    m = theme_color_map("origin", "daylight")
    assert len(m) == 23
    assert m["#141414"] == "#f2ede2" and m["#ffd27f"] == "#bf4e12" and m["#dddddd"] == "#2b2722"
    # 反向映射回到 origin
    back = theme_color_map("daylight", "origin")
    for old_hex, day_hex in m.items():
        assert remap_color(day_hex, back) == old_hex
    # 跨主题：daylight→nordic 的 bg
    assert theme_color_map("daylight", "nordic")["#f2ede2"] == "#e8eef4"
    # remap_color：大小写不敏感、未知/空白/非字符串原样。
    assert remap_color("#141414", m) == "#f2ede2"
    assert remap_color(" #FFD27F ", m) == "#bf4e12"
    assert remap_color("#abcdef", m) == "#abcdef"
    assert remap_color("SystemButtonFace", m) == "SystemButtonFace"
    assert remap_color("", m) == "" and remap_color(None, m) is None and remap_color(5, m) == 5
    # 每套主题的 23 色都有映射（无遗漏）
    for a in UI_THEMES:
        for b in UI_THEMES:
            cm = theme_color_map(a, b)
            assert set(cm) == set(palette_for(a).values())
            assert set(cm.values()) == set(palette_for(b).values())
