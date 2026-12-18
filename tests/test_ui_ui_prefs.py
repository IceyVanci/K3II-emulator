# -*- coding: utf-8 -*-
"""v28.0：宿主窗口偏好（ui_prefs 纯逻辑：校验/默认/原子读写；不建 Tk）。"""

import json

import pytest

from k3ii.ui import body as body_mod
from k3ii.ui.ui_prefs import (BODY_THEMES, PANEL_IDS, PREFS_VERSION, default_prefs,
                              load_prefs, prefs_to_layout_kwargs, sanitize_prefs, save_prefs)
from k3ii.ui.ui_theme import UI_THEMES
from k3ii.ui.window_layout import WINDOW_ORDER


def _custom():
    return {
        "version": 1, "ui_theme": "daylight", "body_theme": "studio", "body_face": "back", "auto_arrange": False,
        "positions": {"float": [120, 240], "body": [600, 300]},
        "panels": {"float": {"open": True, "pinned": True, "scale": 2},
                   "body": {"open": True}, "controls": {"open": False}},
    }


def test_defaults_and_catalog_consistency():
    d = default_prefs()
    assert d == {
        "version": PREFS_VERSION, "ui_theme": "origin", "body_theme": "dark", "body_face": "all", "auto_arrange": True,
        "positions": {},
        "panels": {"float": {"open": False, "pinned": False, "scale": 1},
                   "body": {"open": False}, "controls": {"open": False}},
    }
    assert PREFS_VERSION == 1
    assert PANEL_IDS == WINDOW_ORDER == ("float", "body", "controls")
    assert BODY_THEMES == tuple(body_mod.theme_names()) == ("dark", "studio")
    assert set(UI_THEMES) == {"origin", "daylight", "nordic", "midnight", "forest"}
    # 返回新对象：改结果不污染默认
    d["panels"]["float"]["scale"] = 2
    assert default_prefs()["panels"]["float"]["scale"] == 1


def test_sanitize_valid_partial_and_invalid_values():
    clean, w = sanitize_prefs(_custom())
    assert w == [] and clean == _custom()
    # 缺省字段填默认；未知面板/top-level 键忽略。
    p, w = sanitize_prefs({"version": 1, "panels": {"body": {"open": True}, "nope": {"open": True}}, "extra": 1})
    assert w == [] and p["ui_theme"] == "origin" and p["body_theme"] == "dark" and p["body_face"] == "all" and p["auto_arrange"] is True
    assert p["panels"]["body"]["open"] is True and p["panels"]["float"] == {"open": False, "pinned": False, "scale": 1}
    assert "nope" not in p["panels"] and "extra" not in p
    # 非对象顶层 → 默认 + warning
    for bad in (None, 5, "x", [1, 2], True):
        p, w = sanitize_prefs(bad)
        assert p == default_prefs() and len(w) == 1 and "不是 JSON 对象" in w[0]
    # 版本不支持 → 默认 + warning（包括 bool/int/str）
    for ver in (2, 0, "1", True, None):
        p, w = sanitize_prefs({"version": ver, "ui_theme": "midnight"})
        assert p == default_prefs() and w and "version" in w[0]
    # 未知主题/body 主题 → 各自回退 + warning，其它有效字段保留。
    p, w = sanitize_prefs({"version": 1, "ui_theme": "neon", "body_theme": "sepia", "panels": {"controls": {"open": True}}})
    assert p["ui_theme"] == "origin" and p["body_theme"] == "dark" and p["panels"]["controls"]["open"] is True
    assert len(w) == 2 and any("ui_theme" in x for x in w) and any("body_theme" in x for x in w)
    # body_face（v29）：合法四值；非法回退 all + warning。
    for f in ("all", "front", "back", "top"):
        p, w = sanitize_prefs({"version": 1, "body_face": f})
        assert p["body_face"] == f and w == []
    for bad in ("left", "", "ALL", 3, None):
        p, w = sanitize_prefs({"version": 1, "body_face": bad})
        assert p["body_face"] == "all" and len(w) == 1 and "body_face" in w[0]
    # auto_arrange（v30）：严格布尔；非法回退 True + warning。
    for val in (True, False):
        p, w = sanitize_prefs({"version": 1, "auto_arrange": val})
        assert p["auto_arrange"] is val and w == []
    for bad in (0, 1, "false", None, []):
        p, w = sanitize_prefs({"version": 1, "auto_arrange": bad})
        assert p["auto_arrange"] is True and len(w) == 1 and "auto_arrange" in w[0]
    # positions（v32）：{panel:[x,y]} 整数 ±100000（bool 不算）；非法值逐项忽略+warning；未知 panel 忽略。
    p, w = sanitize_prefs({"version": 1, "positions": {"float": [120, 240], "body": [-30, 0]}})
    assert p["positions"] == {"float": [120, 240], "body": [-30, 0]} and w == []
    for bad in ({"float": [1]}, {"float": [1, 2, 3]}, {"float": ["1", "2"]}, {"float": [True, 2]},
                {"float": [-100001, 2]}, {"float": "x"}, {"float": [1.0, 2]}):
        p, w = sanitize_prefs({"version": 1, "positions": bad})
        assert p["positions"] == {} and w and "positions" in w[0]
    p, w = sanitize_prefs({"version": 1, "positions": [1, 2]})
    assert p["positions"] == {} and any("positions" in x for x in w)
    p, w = sanitize_prefs({"version": 1, "positions": {"nope": [1, 2], "float": [5, 6]}})
    assert p["positions"] == {"float": [5, 6]} and w == []
    # 自定义 body_themes 白名单
    p, w = sanitize_prefs({"body_theme": "studio"}, body_themes=("custom",))
    assert p["body_theme"] == "dark" and w
    # panels 非对象 → 默认面板 + warning
    p, w = sanitize_prefs({"version": 1, "panels": []})
    assert p["panels"] == default_prefs()["panels"] and any("panels 不是对象" in x for x in w)
    # 单个面板非对象/布尔类型错误/scale 非法：逐项回退 + warnings；合法项仍生效。
    raw = {"version": 1, "panels": {"float": {"open": "yes", "pinned": 1, "scale": 3},
                                             "body": "oops", "controls": {"open": 1}}}
    p, w = sanitize_prefs(raw)
    assert p["panels"] == default_prefs()["panels"]
    assert len(w) == 5, w
    assert any("float.open" in x for x in w) and any("float.pinned" in x for x in w)
    assert any("float.scale" in x for x in w) and any("panels.body" in x for x in w)
    assert any("controls.open" in x for x in w)
    p, w = sanitize_prefs({"version": 1, "panels": {"float": {"open": True, "pinned": False, "scale": True}, "controls": {"open": True}}})
    assert p["panels"]["float"]["open"] is True and p["panels"]["float"]["pinned"] is False
    assert p["panels"]["float"]["scale"] == 1 and p["panels"]["controls"]["open"] is True
    assert len(w) == 1 and "scale" in w[0]
    # scale 合法 2；浮点 2.0 不是 int → 非法回退 1（严格 JSON 整数）
    p, w = sanitize_prefs({"version": 1, "panels": {"float": {"scale": 2}}})
    assert p["panels"]["float"]["scale"] == 2 and w == []
    p, w = sanitize_prefs({"version": 1, "panels": {"float": {"scale": 2.0}}})
    assert p["panels"]["float"]["scale"] == 1 and w


def test_prefs_to_layout_kwargs():
    k = prefs_to_layout_kwargs(default_prefs())
    assert k == {"opened": {}, "pinned": {}, "scales": {}}
    k = prefs_to_layout_kwargs(_custom())
    assert k == {"opened": {"float": True, "body": True}, "pinned": {"float": True}, "scales": {"float": 2}}
    # 与 WindowLayout 构造兼容（纯逻辑）
    from k3ii.ui.window_layout import WindowLayout
    wl = WindowLayout(**k)
    assert wl.open_ids() == ("float", "body")
    assert wl.is_pinned("float") is True and wl.is_pinned("body") is False
    assert wl.scale("float") == 2 and wl.scale("controls") == 1
    # 输入里非法字段也会被 sanitize 后忽略（不抛）
    k2 = prefs_to_layout_kwargs({"version": 1, "panels": {"float": {"open": True, "scale": 7}, "body": {"open": True}}})
    assert k2 == {"opened": {"float": True, "body": True}, "pinned": {}, "scales": {}}


def test_save_load_roundtrip_atomic_and_errors(tmp_path):
    p = tmp_path / "nested" / "prefs.json"
    assert save_prefs(p, _custom()) == (True, [])
    assert p.exists() and not p.with_name(p.name + ".tmp").exists()
    raw = json.loads(p.read_text(encoding="utf-8"))
    assert raw == _custom() and raw["panels"]["float"]["scale"] == 2
    prefs, w, loaded = load_prefs(p)
    assert loaded is True and w == [] and prefs == _custom()
    # 原地覆盖写 + 清理旧 tmp 残留（若存在）
    stale = p.with_name(p.name + ".tmp"); stale.write_text("old", encoding="utf-8")
    newer = _custom(); newer["ui_theme"] = "nordic"; newer["panels"]["float"]["scale"] = 1; newer["panels"]["body"]["open"] = False
    assert save_prefs(p, newer) == (True, [])
    assert not stale.exists() and load_prefs(p)[0] == newer
    # None/空 path 不写、安全 False
    for bad in (None, "", "   "):
        ok, ww = save_prefs(bad, _custom())
        assert ok is False and ww
        assert load_prefs(bad) == (default_prefs(), [], False)
    # 缺失文件 → 默认/无警告/loaded False
    assert load_prefs(tmp_path / "missing.json") == (default_prefs(), [], False)
    # 坏 JSON → 默认 + 警告，loaded False，不崩溃
    bad = tmp_path / "bad.json"; bad.write_text("{not json", encoding="utf-8")
    pr, ww, loaded = load_prefs(bad)
    assert pr == default_prefs() and loaded is False and ww and "读取偏好失败" in ww[0]
    # 不支持版本/未知主题文件 → loaded True + 规范回退 + warnings
    future = tmp_path / "future.json"; future.write_text(json.dumps({"version": 99, "ui_theme": "midnight"}), encoding="utf-8")
    pr, ww, loaded = load_prefs(future)
    assert loaded is True and pr == default_prefs() and any("version" in x for x in ww)
    weird = tmp_path / "weird.json"; weird.write_text(json.dumps({"version": 1, "ui_theme": "neon", "panels": {"float": {"scale": 9}}}), encoding="utf-8")
    pr, ww, loaded = load_prefs(weird)
    assert loaded is True and pr == default_prefs() and len(ww) == 2
    # 写入前先 sanitize：非法输入写盘的是规范默认 + warnings
    p2 = tmp_path / "clean.json"
    ok, ww = save_prefs(p2, {"version": 1, "ui_theme": "neon", "panels": {"float": {"open": True}}})
    assert ok is True and ww and json.loads(p2.read_text(encoding="utf-8"))["ui_theme"] == "origin"
    assert json.loads(p2.read_text(encoding="utf-8"))["panels"]["float"]["open"] is True
    # 写失败（父路径是普通文件）→ (False, warnings)，不抛、不残留 tmp
    blocker = tmp_path / "blocker"; blocker.write_text("x", encoding="utf-8")
    ok, ww = save_prefs(blocker / "prefs.json", _custom())
    assert ok is False and any("写入偏好失败" in x for x in ww)
    assert not (blocker / "prefs.json.tmp").exists()
