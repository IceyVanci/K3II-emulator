# -*- coding: utf-8 -*-
"""v22.0：宿主参数台 + 窗口按键说明的纯逻辑/接线测试（不依赖 Tk 根窗口）。"""

import io

import pytest

from k3ii.ui.hostparams import HostParams, PARAM_ORDER, PARAM_SPECS
from k3ii.ui import realscreen as R
from k3ii.ui.keylabels import KEY_HELP, REALSCREEN_KEY_ORDER, generic_key_help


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


def test_host_params_defaults_step_clamp_and_liveview_mapping():
    hp = HostParams()
    assert hp.status_values() == {k: R.STANDBY_EXAMPLE[k] for k in PARAM_ORDER}
    assert hp.status_values() == {"shutter": "1/4000", "aperture": "F 5.6", "iso": "12800", "ev": "+1.0"}
    assert hp.changed_keys() == () and hp.liveview_overrides() == {}
    # 步进/端点 clamp：shutter 默认 1/4000（index 1），-1 到 1/8000 后不再动
    assert hp.step("shutter", -1) is True and hp.value("shutter") == "1/8000"
    assert hp.step("shutter", -1) is False and hp.value("shutter") == "1/8000"
    assert hp.changed_keys() == ("shutter",)
    assert hp.step("aperture", 1) is True and hp.value("aperture") == "F 8.0"
    assert hp.step("iso", 1) is True and hp.value("iso") == "25600"
    assert hp.step("iso", 1) is False and hp.value("iso") == "25600"
    assert hp.step("ev", 1) is True and hp.value("ev") == "+1.5"
    assert hp.changed_keys() == ("shutter", "aperture", "iso", "ev")
    # Live View 覆盖格式：光圈去空格、EV 加 EV 后缀；只含改过的参数
    assert hp.liveview_overrides() == {"shutter": "1/8000", "aperture": "F8.0",
                                       "iso": "25600", "ev": "+1.5EV"}
    hp.step("iso", -4)
    assert hp.value("iso") == "1600" and hp.liveview_overrides()["iso"] == "1600"
    hp.reset()
    assert hp.changed_keys() == () and hp.liveview_overrides() == {}
    assert hp.status_values() == {"shutter": "1/4000", "aperture": "F 5.6", "iso": "12800", "ev": "+1.0"}
    assert [r["label"] for r in hp.rows()] == ["快门速度", "光圈", "ISO", "曝光补偿"]
    assert [r["value"] for r in hp.rows()] == ["1/4000", "F 5.6", "12800", "+1.0"]
    assert all(r["changed"] is False for r in hp.rows())
    with pytest.raises(KeyError):
        hp.step("nope", 1)


def test_host_params_drive_status_info_and_liveview_text(monkeypatch):
    base_status, s0 = _texts(monkeypatch, R.render_status)
    assert {"1/4000", "F 5.6", "12800", "+1.0"} <= set(s0)
    base_lv, l0 = _texts(monkeypatch, R.render_liveview)
    assert {"1/2000", "F2.8", "1600", "+1.7EV"} <= set(l0)
    base_sel = _png(R.render_info_select())
    hp = HostParams()
    # 默认值逐字节不变（A/现有屏不回归）；values={} / 未调整时与无参数调用同字节
    assert _png(R.render_status()) == _png(R.render_status(values=hp.status_values())) == _png(base_status)
    assert _png(R.render_liveview()) == _png(R.render_liveview(values=hp.liveview_overrides())) == _png(base_lv)
    assert _png(R.render_info_select(values=hp.status_values())) == base_sel
    for key, delta in (("shutter", 1), ("aperture", 1), ("iso", -1), ("ev", 1)):
        assert hp.step(key, delta) is True
    st, s1 = _texts(monkeypatch, R.render_status, values=hp.status_values())
    assert {"1/2000", "F 8.0", "6400", "+1.5"} <= set(s1)
    assert not ({"1/4000", "F 5.6", "12800", "+1.0"} & set(s1))
    lv, l1 = _texts(monkeypatch, R.render_liveview, values=hp.liveview_overrides())
    assert {"1/2000", "F8.0", "6400", "+1.5EV"} <= set(l1)
    assert not ({"1/2000", "F2.8", "1600", "+1.7EV"} - {"1/2000"}) & set(l1)
    sel, sel_texts = _texts(monkeypatch, R.render_info_select, values=hp.status_values())
    assert "1/2000" in sel_texts and "+1.5" in sel_texts
    assert _png(st) != _png(base_status) and _png(lv) != _png(base_lv) and _png(sel) != base_sel


def test_realstatus_source_adjust_reset_info_and_liveview_png(tmp_path):
    src = R.RealStatusSource(tmp_path / "x.png")
    base = src.capture()
    assert base["info"]["host_params"] == {"shutter": "1/4000", "aperture": "F 5.6", "iso": "12800", "ev": "+1.0"}
    assert base["info"]["host_param_overrides"] == []
    base_bytes = (tmp_path / "x.png").read_bytes()
    assert src.adjust_host_param("shutter", 1) is True     # 1/4000 → 1/2000
    assert src.adjust_host_param("iso", -1) is True        # 12800 → 6400
    info = src.capture()["info"]
    assert info["host_params"]["shutter"] == "1/2000" and info["host_params"]["iso"] == "6400"
    assert info["host_param_overrides"] == ["shutter", "iso"]
    st_bytes = (tmp_path / "x.png").read_bytes()
    assert st_bytes != base_bytes
    assert st_bytes == _png(R.render_status(values=src.host_params.status_values()))
    # Live View 页：只覆盖改过的 shutter/iso，其余仍手册示例（aperture F2.8, ev +1.7EV）
    assert src.handle_key("LIVE") is True and src.page == "liveview"
    info = src.capture()["info"]
    assert info["host_param_overrides"] == ["shutter", "iso"]
    lv_bytes = (tmp_path / "x.png").read_bytes()
    assert lv_bytes == _png(R.render_liveview(values={"shutter": "1/2000", "iso": "6400"}))
    assert lv_bytes != _png(R.render_liveview())
    assert src.handle_key("LIVE") is True and src.page == "status"
    # reset：清空 override；Status 回默认字节；info 同步
    src.capture()
    assert src.reset_host_params() is True
    assert src.reset_host_params() is False
    info = src.capture()["info"]
    assert info["host_param_overrides"] == [] and info["host_params"]["shutter"] == "1/4000"
    assert (tmp_path / "x.png").read_bytes() == base_bytes


def test_realstatus_key_help_text_covers_contexts_and_keys(tmp_path):
    src = R.RealStatusSource(tmp_path / "x.png")
    keys = ("DISP", "LIVE", "PLAY", "4WL 左", "4WR 右", "4WOK", "AF", "S1 半按", "S2 全按", "MENU", "KEY91")
    def help():
        t, b = src.key_help_text()
        assert all(k in b for k in keys), (t, b)
        assert "不可点" in b and "参数调节" in b
        return t, b
    t, b = help()
    assert "Status Screen" in t and "DISP → Control Panel" in b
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
    # 通用兜底覆盖 realscreen key order 的每一个键
    gen = generic_key_help(REALSCREEN_KEY_ORDER)
    assert all(k in gen for k in ("DISP", "LIVE", "PLAY", "4WL 左", "4WR 右", "4WOK", "AF", "S1 半按", "S2 全按", "MENU", "KEY91"))
    assert set(KEY_HELP) >= {"AF", "S1", "S2", "KEY8F", "KEY90", "KEY91", "LIVE", "PLAY", "4WL", "4WR", "4WOK"}


def test_tkapp_host_param_step_reset_wiring_without_tk(tmp_path):
    from k3ii.ui.app import TkApp
    class _Lab:
        def __init__(self):
            self.opts = {}
        def config(self, **kw):
            self.opts.update(kw)
    src = R.RealStatusSource(tmp_path / "x.png")
    app = TkApp.__new__(TkApp)
    app.screen = src
    app._param_labels = {k: _Lab() for k in PARAM_ORDER}
    app.statuses = []
    app._set_status = lambda text, sticky=0.0: app.statuses.append(text)
    app.captures = []
    app.capture = lambda clean=True: app.captures.append(clean)
    app._refresh_param_labels()
    assert app._step_param("shutter", 1) is True
    assert app._param_labels["shutter"].opts["text"] == "1/2000"
    assert app._param_labels["shutter"].opts["fg"] == "#ffd27f"
    assert app.captures == [False]
    assert "宿主参数：快门速度 = 1/2000" in app.statuses[-1] and "非固件参数" in app.statuses[-1]
    assert app._param_labels["aperture"].opts["text"] == "F 5.6"
    assert app._reset_host_params() is True
    assert app._param_labels["shutter"].opts["text"] == "1/4000" and app._param_labels["shutter"].opts["fg"] == "#ffffff"
    assert app.captures == [False, False]
    assert app._reset_host_params() is False and "已是手册示例值" in app.statuses[-1]

