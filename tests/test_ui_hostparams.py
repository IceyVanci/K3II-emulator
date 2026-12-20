# -*- coding: utf-8 -*-
"""v23.0：宿主参数目录 v2（16 项 / 5 组）+ 动态渲染 + 窗口接线测试（不依赖 Tk 根窗口）。

v22 的 4 项契约在这里按 v23 更新（16 项；默认 render 逐字节不变）；新增：
  * 目录/分组/default/step/clamp/reset_key/liveview 映射；
  * 每一项 changed 后至少一处可见文本/像素变化；7 个无独立字段项只在 changed 时出现 host 注记；
  * RealStatusSource 接线、host_dial_targets info、帮助文案；TkApp 参数台→拨轮读数同步。
"""

import hashlib
import io
import os
import pathlib

import pytest

from k3ii.ui.hostparams import (PARAM_GROUPS, PARAM_ORDER, PARAM_SPECS,
                                GROUP_OF, GROUP_LABELS, STATUS_NOTE_FIELDS,
                                LIVEVIEW_SHARED, LIVEVIEW_OVERRIDE_ORDER, HostParams)
from k3ii.ui import realscreen as R
from k3ii.ui.keylabels import KEY_HELP, REALSCREEN_KEY_ORDER, generic_key_help


V23_DEFAULTS = {
    "exposure_mode": "P", "shutter": "1/4000", "aperture": "F 5.6", "iso": "12800",
    "ev": "+1.0", "metering": "SPOT", "focus": "AF.S", "wb": "AWB",
    "wb_fine": "WB G1 A1", "custom_image": "BRIGHT", "filter": "HDR AUTO",
    "format": "RAW", "jpeg_pixels": "24M", "jpeg_quality": "BEST",
    "drive_mode": "SINGLE", "flash_mode": "AUTO",
}

LV_KEYS = ("exposure_mode", "shutter", "aperture", "iso", "ev", "wb", "filter", "format")

# 每项：step 方向 / 步进后预期可见 token（Status；LV 另列）；注意 shutter 往小步进、metering 往 -1。
VISIBLE_CASES = (
    ("exposure_mode", 1, "Sv", "Sv"),
    ("shutter", -1, "1/8000", "1/8000"),
    ("aperture", 1, "F 8.0", "F8.0"),
    ("iso", 1, "25600", "25600"),
    ("ev", 1, "+1.5", "+1.5EV"),
    ("metering", -1, "CENTER", None),
    ("focus", 1, "AF.C", None),
    ("wb", 1, "MAWB", "MAWB"),
    ("wb_fine", 1, "WB G2 A2", None),
    ("custom_image", 1, "CUSTOM NATURAL", None),
    ("filter", 1, "FILTER HDR 1", "HDR 1"),
    ("format", 1, "FORMAT JPEG", "JPEG"),
    ("jpeg_pixels", 1, "PIXELS 14M", None),
    ("jpeg_quality", 1, "QUALITY BETTER", None),
    ("drive_mode", 1, "DRIVE CONT-H", None),
    ("flash_mode", 1, "FLASH AUTO-R", None),
)


def _texts(monkeypatch, fn, *a, **k):
    seen = []
    orig = R._text
    def spy(d, xy, s, size=14, fill=R.TEXT, anchor="la"):
        seen.append(str(s))
        return orig(d, xy, s, size, fill, anchor)
    monkeypatch.setattr(R, "_text", spy)
    try:
        im = fn(*a, **k)
    finally:
        monkeypatch.setattr(R, "_text", orig)
    return im, seen


def _png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _sha(im):
    return hashlib.sha256(_png(im)).hexdigest()


def _has_win_font():
    windir = os.environ.get("WINDIR", r"C:\Windows")
    return any(os.path.exists(os.path.join(windir, "Fonts", n))
               for n in ("arialbd.ttf", "segoeuib.ttf", "arial.ttf"))


def test_host_params_v23_catalog_groups_and_defaults():
    assert len(PARAM_ORDER) == 16
    assert PARAM_ORDER == ("exposure_mode", "shutter", "aperture", "iso", "ev",
                           "metering", "focus", "wb", "wb_fine", "custom_image",
                           "filter", "format", "jpeg_pixels", "jpeg_quality",
                           "drive_mode", "flash_mode")
    assert tuple(PARAM_SPECS) == PARAM_ORDER
    assert [g[1] for g in PARAM_GROUPS] == ["曝光", "测光·对焦", "色彩·效果", "画质", "驱动·闪光"]
    assert [len(g[2]) for g in PARAM_GROUPS] == [5, 2, 4, 3, 2]
    assert tuple(k for _g, _l, ks in PARAM_GROUPS for k in ks) == PARAM_ORDER
    assert GROUP_OF["exposure_mode"] == "exposure" and GROUP_OF["ev"] == "exposure"
    assert GROUP_OF["wb"] == "color" and GROUP_OF["jpeg_quality"] == "quality"
    assert GROUP_OF["flash_mode"] == "drive_flash"
    assert GROUP_LABELS["exposure"] == "曝光" and GROUP_LABELS["drive_flash"] == "驱动·闪光"
    assert STATUS_NOTE_FIELDS == (("custom_image", "CUSTOM"), ("filter", "FILTER"),
                                  ("format", "FORMAT"), ("jpeg_pixels", "PIXELS"),
                                  ("jpeg_quality", "QUALITY"), ("drive_mode", "DRIVE"),
                                  ("flash_mode", "FLASH"))
    assert LIVEVIEW_SHARED == ("exposure_mode", "wb", "filter", "format")
    assert LIVEVIEW_OVERRIDE_ORDER == ("exposure_mode", "shutter", "aperture", "iso", "ev", "wb", "filter", "format")
    hp = HostParams()
    assert hp.status_values() == V23_DEFAULTS
    assert hp.changed_keys() == () and hp.liveview_overrides() == {}
    rows = hp.rows()
    assert len(rows) == 16
    assert all({"key", "label", "value", "group", "changed", "can_prev", "can_next", "index", "count"} <= set(r) for r in rows)
    assert [r["key"] for r in hp.rows()] == list(PARAM_ORDER)
    assert [r["group"] for r in hp.rows()] == [GROUP_OF[k] for k in PARAM_ORDER]
    assert all(r["changed"] is False for r in hp.rows())
    assert all(r["value"] == V23_DEFAULTS[r["key"]] for r in hp.rows())
    assert all(r["can_prev"] == (r["index"] > 0) for r in hp.rows())
    assert all(r["can_next"] == (r["index"] < r["count"] - 1) for r in hp.rows())
    by = {r["key"]: r for r in hp.rows()}
    assert by["exposure_mode"]["can_prev"] is False and by["exposure_mode"]["can_next"] is True
    assert by["metering"]["can_next"] is False and by["metering"]["value"] == "SPOT"
    groups = hp.group_rows()
    assert [len(g[2]) for g in groups] == [5, 2, 4, 3, 2]
    assert [g[1] for g in groups] == ["曝光", "测光·对焦", "色彩·效果", "画质", "驱动·闪光"]
    assert [r["key"] for g in groups for r in g[2]] == list(PARAM_ORDER)
    assert groups[0][0] == "exposure" and groups[-1][0] == "drive_flash"


def test_host_params_step_clamp_reset_key_and_liveview_mapping():
    hp = HostParams()
    assert hp.step("shutter", -1) is True and hp.value("shutter") == "1/8000"
    assert hp.step("shutter", -1) is False and hp.value("shutter") == "1/8000"
    assert hp.step("aperture", 1) is True and hp.value("aperture") == "F 8.0"
    assert hp.step("iso", 1) is True and hp.value("iso") == "25600"
    assert hp.step("iso", 1) is False and hp.value("iso") == "25600"
    assert hp.step("ev", 1) is True and hp.value("ev") == "+1.5"
    assert hp.changed_keys() == ("shutter", "aperture", "iso", "ev")
    assert hp.liveview_overrides() == {"shutter": "1/8000", "aperture": "F8.0",
                                       "iso": "25600", "ev": "+1.5EV"}
    # 只在 LV 有文本字段的键 + 共用键才进 liveview override；其余不污染 LV。
    assert hp.step("metering", -1) is True and hp.value("metering") == "CENTER"
    assert hp.step("focus", 1) is True and hp.value("focus") == "AF.C"
    assert hp.step("custom_image", 1) is True and hp.value("custom_image") == "NATURAL"
    assert hp.step("jpeg_pixels", 1) is True and hp.value("jpeg_pixels") == "14M"
    assert hp.step("drive_mode", 1) is True and hp.value("drive_mode") == "CONT-H"
    assert set(hp.liveview_overrides()) == {"shutter", "aperture", "iso", "ev"}
    # 全部 16 项 +1（SPOT 是 metering 末项，为 True 单独测）-1；检查 LV 覆盖集合与换算。
    hp2 = HostParams()
    for k in PARAM_ORDER:
        if k == "metering":
            assert hp2.step(k, -1) is True
        elif k == "shutter":
            assert hp2.step(k, -1) is True
        else:
            assert hp2.step(k, 1) is True, k
    assert hp2.changed_keys() == PARAM_ORDER
    assert hp2.liveview_overrides() == {"exposure_mode": "Sv", "shutter": "1/8000",
                                        "aperture": "F8.0", "iso": "25600",
                                        "ev": "+1.5EV", "wb": "MAWB",
                                        "filter": "HDR 1", "format": "JPEG"}
    assert tuple(hp2.liveview_overrides()) == LIVEVIEW_OVERRIDE_ORDER   # 单一来源，顺序稳定
    # reset_key 只清一个键；端点/未知键行为。
    assert hp2.reset_key("ev") is True and hp2.reset_key("ev") is False
    assert hp2.value("ev") == "+1.0" and hp2.value("shutter") == "1/8000"
    assert hp2.reset_key("metering") is True and hp2.value("metering") == "SPOT"
    hp2.reset()
    assert hp2.changed_keys() == () and hp2.liveview_overrides() == {}
    assert hp2.status_values() == V23_DEFAULTS
    for bad in ("nope", "front", ""):
        with pytest.raises(KeyError):
            hp.step(bad, 1)
        with pytest.raises(KeyError):
            hp.reset_key(bad)


def test_default_render_bytes_unchanged_vs_v22():
    hp = HostParams()
    st = R.render_status()
    st2 = R.render_status(values=hp.status_values())
    lv = R.render_liveview()
    lv2 = R.render_liveview(values=hp.liveview_overrides())
    sel = R.render_info_select()
    sel2 = R.render_info_select(values=hp.status_values())
    assert _png(st) == _png(st2) and _png(lv) == _png(lv2) and _png(sel) == _png(sel2)
    # Control Panel / Playback 本轮未接宿主参数（仍手册示例）；确保渲染调用没被破坏。
    assert R.render_panel().size == (480, 320) and R.render_panel_lv().size == (480, 320)
    assert R.render_panel_c().size == (480, 320) and R.render_pb_standard().size == (480, 320)
    if _has_win_font():
        # v22 收口时记录的正常字体默认 hash；默认透传 16 项后必须仍逐字节相同。
        assert _sha(st) == "efca484d93706acca827c11f1d6df60c685ee76a6d0268956faf1617140277fa"
        assert _sha(lv) == "c174014667294538c13ab24512da1f6c623f02e0baf6e43cceb2b1d5d8962d59"
        assert _sha(sel) == "714bd8c72b5816a4cccf49e09fb342e8df55ebcbfa87c8ad65031a7b435483a8"
        assert _sha(R.render_panel()) == "e0759a4e8bcdf3efc74c4c163a88872601646cea01e90e698da98ae4572c1c60"
        assert _sha(R.render_panel_lv()) == "dcf0486b6de0d52a0b9c921a7045e75535b1c47d7ab5bd65f33a545ba6576474"
        assert _sha(R.render_panel_c()) == "acf18b8f0e384115ab778ccd61a02c5d63cba0feee26266dc21ce04f0d1adaa5"


def test_each_of_16_params_changes_visible_status_and_shared_lv(monkeypatch):
    base_st, base_st_texts = _texts(monkeypatch, R.render_status)
    base_lv, base_lv_texts = _texts(monkeypatch, R.render_liveview)
    base_st_png, base_lv_png = _png(base_st), _png(base_lv)
    assert "host demo" not in " ".join(base_st_texts)
    assert "CUSTOM" not in " ".join(base_st_texts) and "FILTER" not in " ".join(base_st_texts)
    for key, delta, st_token, lv_token in VISIBLE_CASES:
        hp = HostParams()
        assert hp.step(key, delta) is True, key
        im, seen = _texts(monkeypatch, R.render_status, values=hp.status_values())
        joined = " ".join(seen)
        assert st_token in joined, (key, st_token, seen)
        assert _png(im) != base_st_png, key
        ov = hp.liveview_overrides()
        if key in LV_KEYS:
            assert key in ov, key
            lim, lseen = _texts(monkeypatch, R.render_liveview, values=ov)
            assert lv_token in " ".join(lseen), (key, lv_token, lseen)
            assert _png(lim) != base_lv_png, key
        else:
            assert key not in ov and ov == {}, key
            lim, lseen = _texts(monkeypatch, R.render_liveview, values=ov)
            assert _png(lim) == base_lv_png, key
    # Info selection 底层是 Status：changed 也透传。
    hp = HostParams()
    assert hp.step("metering", -1) is True
    im, seen = _texts(monkeypatch, R.render_info_select, values=hp.status_values())
    assert "CENTER" in " ".join(seen)


def test_host_note_only_for_changed_advanced_fields_and_resets(monkeypatch):
    hp = HostParams()
    assert R._host_note_text(hp.status_values()) == ""
    im0, seen0 = _texts(monkeypatch, R.render_status, values=hp.status_values())
    assert "host demo" not in " ".join(seen0)
    assert hp.step("custom_image", 1) is True       # BRIGHT -> NATURAL
    assert hp.step("drive_mode", 1) is True          # SINGLE -> CONT-H
    assert R._host_note_text(hp.status_values()) == "CUSTOM NATURAL · DRIVE CONT-H"
    im1, seen1 = _texts(monkeypatch, R.render_status, values=hp.status_values())
    joined = " ".join(seen1)
    assert "host demo" in joined and "CUSTOM NATURAL" in joined and "DRIVE CONT-H" in joined
    assert _png(im1) != _png(im0)
    # 只改非注记字段（例如 metering）不应画注记。
    assert hp.step("metering", -1) is True
    assert R._host_note_text(hp.status_values()) == "CUSTOM NATURAL · DRIVE CONT-H"
    # 7 项全改：注记包含全部标签；像素改变且文本全部出现（允许折行）。
    hp2 = HostParams()
    for k in ("custom_image", "filter", "format", "jpeg_pixels", "jpeg_quality", "drive_mode", "flash_mode"):
        assert hp2.step(k, 1) is True, k
    note = R._host_note_text(hp2.status_values())
    for tok in ("CUSTOM NATURAL", "FILTER HDR 1", "FORMAT JPEG", "PIXELS 14M",
                "QUALITY BETTER", "DRIVE CONT-H", "FLASH AUTO-R"):
        assert tok in note, (tok, note)
    im2, seen2 = _texts(monkeypatch, R.render_status, values=hp2.status_values())
    joined2 = " ".join(seen2)
    for tok in ("host demo", "CUSTOM NATURAL", "FILTER HDR 1", "FORMAT JPEG", "PIXELS 14M",
                "QUALITY BETTER", "DRIVE CONT-H", "FLASH AUTO-R"):
        assert tok in joined2, (tok, joined2)
    assert _png(im2) != _png(im0)
    # 全部恢复默认 → 注记消失 + 逐字节回到默认。
    hp2.reset()
    assert R._host_note_text(hp2.status_values()) == ""
    assert _png(R.render_status(values=hp2.status_values())) == _png(im0)


def test_realstatus_source_v23_adjust_dials_info_and_liveview(tmp_path):
    src = R.RealStatusSource(tmp_path / "x.png")
    base = src.capture()
    assert base["info"]["host_params"] == V23_DEFAULTS
    assert base["info"]["host_param_overrides"] == []
    assert base["info"]["host_dial_targets"] == {"front": "shutter", "rear": "aperture"}
    base_bytes = (tmp_path / "x.png").read_bytes()
    assert src.adjust_host_param("shutter", 1) is True     # 1/4000 -> 1/2000
    assert src.adjust_host_param("iso", -1) is True        # 12800 -> 6400
    info = src.capture()["info"]
    assert info["host_params"]["shutter"] == "1/2000" and info["host_params"]["iso"] == "6400"
    assert info["host_param_overrides"] == ["shutter", "iso"]
    assert (tmp_path / "x.png").read_bytes() == _png(R.render_status(values=src.host_params.status_values()))
    # Live View 页：只有已改的 shared 键进入 overrides；其余仍手册示例。
    assert src.handle_key("LIVE") is True and src.page == "liveview"
    info = src.capture()["info"]
    assert info["host_param_overrides"] == ["shutter", "iso"]
    assert (tmp_path / "x.png").read_bytes() == _png(
        R.render_liveview(values={"shutter": "1/2000", "iso": "6400"}))
    assert (tmp_path / "x.png").read_bytes() != _png(R.render_liveview())
    # reset 全部示例 → 清 overrides；仍在 liveview 页 → 默认 LV 字节；回 status → 默认 status 字节。
    assert src.reset_host_params() is True
    assert src.reset_host_params() is False
    info = src.capture()["info"]
    assert info["host_param_overrides"] == [] and info["host_params"] == V23_DEFAULTS
    assert (tmp_path / "x.png").read_bytes() == _png(R.render_liveview())
    assert src.handle_key("LIVE") is True and src.page == "status"
    src.capture()
    assert (tmp_path / "x.png").read_bytes() == base_bytes
    # reset_key 单键；新参数状态影响 Status。
    assert src.adjust_host_param("exposure_mode", 2) is True and src.host_params.value("exposure_mode") == "Tv"
    assert src.adjust_host_param("drive_mode", 1) is True
    assert src.host_params.changed_keys() == ("exposure_mode", "drive_mode")
    assert src.host_params.liveview_overrides() == {"exposure_mode": "Tv"}
    assert src.reset_host_param("drive_mode") is True and src.reset_host_param("drive_mode") is False
    assert src.host_params.changed_keys() == ("exposure_mode",)


def test_realstatus_key_help_text_covers_contexts_and_keys_v23(tmp_path):
    src = R.RealStatusSource(tmp_path / "x.png")
    keys = ("DISP", "LIVE", "PLAY", "4WU 上", "4WD 下", "4WL 左", "4WR 右", "4WOK", "AF", "S1 半按", "S2 全按", "MENU", "KEY91")
    def help():
        t, b = src.key_help_text()
        assert all(k in b for k in keys), (t, b)
        assert "不可点" in b and "参数调节" in b
        assert "虚拟前/后拨轮" in b and "16 项" in b and "轮心" in b
        return t, b
    t, b = help()
    assert "Status Screen" in t and "DISP → Control Panel" in b
    assert "虚拟前/后拨轮" in b and "16 项宿主参数" in b
    assert src.handle_key("KEY8F") is True and "Control Panel · A 模式" in help()[0]
    assert "4WR 右 → Live View 面板" in help()[1] and "4WL 左 → C 模式" in help()[1]
    assert src.handle_key("4WR") is True and "Live View 面板" in help()[0]
    assert "4WL 左 → A 模式" in help()[1] and "4WR 右 → C 模式" in help()[1]
    assert src.handle_key("4WR") is True and "C 模式" in help()[0]
    assert "4WR 右 → A 模式" in help()[1] and "4WL 左 → Live View 面板" in help()[1]
    assert src.handle_key("KEY8F") is True and "Shooting Info Display selection" in help()[0]
    assert src.handle_key("LIVE") is True and "Live View 页" in help()[0] and "DISP 在本页无动作" in help()[1]
    assert src.handle_key("LIVE") is True and "Shooting Info Display selection" in help()[0]
    assert src.handle_key("KEY8F") is True and "Status Screen" in help()[0]
    assert src.handle_key("PLAY") is True and "Playback · Standard" in help()[0]
    assert src.handle_key("KEY8F") is True and "selection 浮层" in help()[0]
    assert src.handle_key("4WOK") is True and "Playback · Standard" in help()[0]
    gen = generic_key_help(REALSCREEN_KEY_ORDER)
    assert all(k in gen for k in ("DISP", "LIVE", "PLAY", "4WU 上", "4WD 下", "4WL 左", "4WR 右", "4WOK", "AF", "S1 半按", "S2 全按", "MENU", "KEY91"))
    assert set(KEY_HELP) >= {"AF", "S1", "S2", "KEY8F", "KEY90", "KEY91", "LIVE", "PLAY", "4WU", "4WD", "4WL", "4WR", "4WOK"}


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


def test_tkapp_param_step_reset_syncs_dial_labels_without_tk(tmp_path):
    app, src = _fake_app(tmp_path)
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert app._step_param("shutter", 1) is True
    assert app._param_labels["shutter"].opts["text"] == "1/2000"
    assert app._param_labels["shutter"].opts["fg"] == "#ffd27f"
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    assert app._dial_value_labels["front"].opts["fg"] == "#ffd27f"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert app.captures == [False]
    assert "宿主参数：快门速度 = 1/2000" in app.statuses[-1] and "非固件参数" in app.statuses[-1]
    # 非拨轮目标（metering）改：参数表更新，但两只拨轮读数不动。
    assert app._step_param("metering", -1) is True
    assert app._param_labels["metering"].opts["text"] == "CENTER"
    assert app._dial_value_labels["front"].opts["text"] == "1/2000"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert app.captures == [False, False]
    # 全部恢复：参数表 + 拨轮读数都回默认；文案含 16 项。
    assert app._reset_host_params() is True
    assert "已恢复手册示例值" in app.statuses[-1] and "16 项" in app.statuses[-1]
    assert app._param_labels["shutter"].opts["text"] == "1/4000"
    assert app._param_labels["shutter"].opts["fg"] == "#ffffff"
    assert app._param_labels["metering"].opts["text"] == "SPOT"
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["front"].opts["fg"] == "#ffffff"
    assert app._dial_value_labels["rear"].opts["text"] == "F 5.6"
    assert app.captures == [False, False, False]
    assert app._reset_host_params() is False and "已是手册示例值" in app.statuses[-1]
    # 16 项标签字典都在；分组对应。
    assert set(app._param_labels) == set(PARAM_ORDER)

def test_host_params_set_value_and_realstatus_mode_hook(tmp_path):
    hp = HostParams()
    assert hp.set_value("exposure_mode", "Tv") is True and hp.value("exposure_mode") == "Tv"
    assert hp.set_value("exposure_mode", "Tv") is False
    assert hp.set_value("focus", "MF") is True and hp.value("focus") == "MF"
    with pytest.raises(ValueError):
        hp.set_value("exposure_mode", "NOPE")
    with pytest.raises(ValueError):
        hp.set_value("focus", None)
    with pytest.raises(KeyError):
        hp.set_value("nope", "x")
    # 非法值不改变原状态
    assert hp.value("exposure_mode") == "Tv" and hp.value("focus") == "MF"
    src = R.RealStatusSource(tmp_path / "x.png")
    assert src.set_host_param("exposure_mode", "Tv") is True
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") is None
    assert src.host_params.changed_keys() == ("exposure_mode",)
    assert src.set_host_param("exposure_mode", "Tv") is False
    assert src.set_host_param("focus", "MF") is True
    assert src.host_params.value("focus") == "MF"
    assert src.set_host_param("focus", "AF.C") is True
    assert src.capture()["info"]["host_params"]["focus"] == "AF.C"
    with pytest.raises(ValueError):
        src.set_host_param("focus", "BOGUS")
    with pytest.raises(KeyError):
        src.set_host_param("nope", "x")
    assert src.reset_host_param("exposure_mode") is True
    assert src.host_dials.target("front") == "shutter" and src.host_dials.target("rear") == "aperture"


def test_tkapp_set_param_value_controls_sync_without_tk(tmp_path):
    app, src = _fake_app(tmp_path)
    class _Ctl:
        def __init__(self):
            self.refreshes = 0
        def refresh(self):
            self.refreshes += 1
    ctl = _Ctl()
    app._panels = {"controls": ctl}
    assert app._set_param_value("focus", "MF") is True
    assert app._param_labels["focus"].opts["text"] == "MF"
    assert app._param_labels["focus"].opts["fg"] == "#ffd27f"
    assert ctl.refreshes >= 1 and app.captures == [False]
    assert "宿主参数：对焦方式 = MF" in app.statuses[-1] and "非固件参数" in app.statuses[-1]
    n = len(app.captures); r0 = ctl.refreshes
    assert app._set_param_value("focus", "MF") is False
    assert len(app.captures) == n and ctl.refreshes == r0
    # 模式 Tv：参数表 + 拨轮目标/读数同步；控制窗被刷新；状态栏说明默认表。
    assert app._set_param_value("exposure_mode", "Tv") is True
    assert app._param_labels["exposure_mode"].opts["text"] == "Tv"
    assert app._dial_target_labels["front"].opts["text"] == "快门速度"
    assert app._dial_target_labels["rear"].opts["text"] == "（未指派）"
    assert app._dial_value_labels["front"].opts["text"] == "1/4000"
    assert app._dial_value_labels["rear"].opts["text"] == "—"
    assert "拨轮目标已按本模式 E-Dial 默认表套用" in app.statuses[-1]
    assert ctl.refreshes > r0
    # 非法值：False + 状态栏；原值不变、不 capture。
    n = len(app.captures)
    assert app._set_param_value("focus", "NOPE") is False
    assert "参数设置失败" in app.statuses[-1]
    assert src.host_params.value("focus") == "MF" and len(app.captures) == n

