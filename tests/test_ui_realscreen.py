# -*- coding: utf-8 -*-
"""手册示意屏（路线 A：按官方手册字段/版式复刻的 K-3 II 屏幕）单测。

2026-12-16 m45 初版；2026-12-17 m48：字段表 golden 对齐手册原文（PDF p.12 Status 26 / PDF p.14
Control Panel 28；依据 _analysis/m47_routea_manual_next.md 审计与 _analysis/refs/k-3-2.txt）。
"""

import pathlib

# 手册 PDF p.12（印刷 p.10）Status Screen 26 项原文（去页码；txt 564–629；m47 §3.2）
MANUAL_STATUS_26 = (
    "Exposure Mode", "AE Lock", "Digital Filter/HDR Capture/Pixel Shift Resolution",
    "Wireless LAN status", "GPS positioning status", "Shake Reduction/Horizon Correction",
    "Battery level", "E-dial guide", "Shutter speed", "Aperture value",
    "EV Compensation/Exposure Bracketing", "EV bar scale", "Sensitivity", "AE Metering",
    "Focus Method", "Card slot number", "File Format", "Image storage capacity",
    "Flash Exposure Compensation", "White Balance fine-tuning", "Drive Mode", "White Balance",
    "Focusing area (AF point)", "Custom Image", "Flash Mode",
    "Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite",
)

# 手册 PDF p.14（印刷 p.12）Control Panel 28 项原文（去页码；txt 805–992；m47 §3.3）
MANUAL_PANEL_28 = (
    "Function name", "Setting", "Card slot number",
    "Number of recordable still pictures/Movie recordable time",
    "ISO AUTO Setting", "Highlight Correction", "Shadow Correction", "Digital Filter",
    "HDR Capture", "Pixel Shift Resolution", "High-ISO NR", "Slow Shutter Speed NR",
    "Distortion Correction", "Peripheral Illumination Correction", "AF Assist Light",
    "AF Mode/Contrast AF", "Focusing area (AF point)/Focus Peaking", "Memory Card Options",
    "File Format", "JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels",
    "Shake Reduction/Movie SR", "AA Filter Simulator", "Exposure Setting",
    "Recording Sound Level", "Playback Sound Volume", "Framerate",
    "Current date and time", "Destination",
)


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
    assert "印刷 p.10" in src.caption and "PDF p.12" in src.caption
    # 手册示例数值标记为示意，不当成机内状态
    assert cap["info"]["example_values"] is True


def test_disp_cycles_status_panel_and_info_select(tmp_path):
    from k3ii.ui.realscreen import (RealStatusSource, CAPTION, CAPTION_PANEL,
                                    CAPTION_SELECT, INFO_SELECT_VIEWFINDER)
    src = RealStatusSource(tmp_path / "rs.png")
    assert src.page == "status" and src.caption == CAPTION
    assert src.handle_key("KEY8F") is True          # DISP：status → panel
    assert src.page == "panel"
    cap = src.capture()
    assert cap["info"]["page"] == "panel"
    assert src.caption == CAPTION_PANEL and "控制面板" in src.caption
    assert src.handle_key("KEY8F") is True          # DISP：panel → select（m49 第三态）
    assert src.page == "select"
    assert src.caption == CAPTION_SELECT
    assert "Shooting Info Display" in src.caption and "仅显示" in src.caption
    assert "印刷 p.13" in src.caption and "PDF p.15" in src.caption
    cap = src.capture()
    assert cap["info"]["page"] == "select"
    assert cap["info"]["options"] == list(INFO_SELECT_VIEWFINDER)
    assert cap["info"]["select_implemented"] is False and "host_demo_only" not in cap["info"]
    assert "印刷 p.13" in cap["info"]["source"] and "PDF p.15" in cap["info"]["source"]
    assert src.handle_key("KEY8F") is True          # DISP：select → status
    assert src.page == "status" and src.caption == CAPTION
    # 别的键不改页（m49：不拿四向/4WOK 假做选择）；KEY90(MENU) 在 v34 改走宿主演示菜单页（见 test_ui_realscreen_menu.py）。
    for k in ("AF", "S1", "S2", "KEY91", "4WU", "4WD", "4WL", "4WR", "4WOK"):
        assert src.handle_key(k) is False
    assert src.handle_key("KEY90") is True and src.page == "menu"


def test_realscreen_does_not_touch_machine():
    """纯 PIL 画图：AST 级确认只 import PIL/stdlib，不 import 固件/unicorn/machine。"""
    import ast
    src = pathlib.Path(__file__).resolve().parents[1] / "k3ii" / "ui" / "realscreen.py"
    text = src.read_text(encoding="utf-8")
    mods = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    # v23/v34：同目录 .hostparams（常量/索引）、.hostdials（拨轮）、.hostmenu（菜单纯状态）可被 realscreen 引用；
    # 三者均为纯 Python，无固件/unicorn/machine 访问。
    assert mods <= {"PIL", "math", "os", "pathlib", "sys", "hostparams", "hostdials", "hostmenu"}, mods
    assert not ({"unicorn", "machine", "k3ii"} & mods), mods
    # 复刻来源与诚实边界必须写在模块里
    assert "官方" in text and "手册" in text and "宿主绘制" in text


def test_run_ui_has_realscreen_flag():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "run_ui.py").read_text(encoding="utf-8")
    assert "--realscreen" in text
    assert "RealStatusSource" in text
    assert "screen_box = (480, 320) if args.realscreen" in text


# ---- m48：字段表 golden（m47 审计：旧测试只断言 len==28，漏了整张表大半对不上手册）----
def test_status_items_are_exact_manual_26_text():
    from k3ii.ui.realscreen import STATUS_ITEMS
    assert len(STATUS_ITEMS) == 26
    assert STATUS_ITEMS == MANUAL_STATUS_26
    # 两处旧截短（m47 §3.2）不得回潮
    assert STATUS_ITEMS[2] == "Digital Filter/HDR Capture/Pixel Shift Resolution"
    assert STATUS_ITEMS[25] == ("Operation guide, and number of shots during "
                                "Multi-exposure, Interval Shooting or Interval Composite")


def test_panel_items_are_exact_manual_28_text():
    from k3ii.ui.realscreen import PANEL_ITEMS
    assert len(PANEL_ITEMS) == 28
    assert PANEL_ITEMS == MANUAL_PANEL_28
    # m47 §3.3 的旧错（不是面板字段 / 旧截短）逐项钉住：不许再混进来
    for wrong in ("Drive Mode", "Flash Mode", "White Balance", "Custom Image",
                  "Focus Method", "Recordable pictures", "Frame rate"):
        assert wrong not in PANEL_ITEMS, wrong
    # 旧表漏掉的 6 项（手册 #11–#15, #22）必须在
    for must in ("High-ISO NR", "Slow Shutter Speed NR", "Distortion Correction",
                 "Peripheral Illumination Correction", "AF Assist Light", "AA Filter Simulator"):
        assert must in PANEL_ITEMS, must
    # #9/#10 顺序：#9 HDR Capture、#10 Pixel Shift Resolution
    assert PANEL_ITEMS[8] == "HDR Capture" and PANEL_ITEMS[9] == "Pixel Shift Resolution"
    # #20 是合并一项（不再拆成 JPEG/Movie 两槽）
    assert PANEL_ITEMS[19] == "JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels"


def test_captions_and_info_pages_are_double_labelled(tmp_path):
    """m47 §3.1：页码口径 PDF=印刷+2；caption 同时给印刷页与 PDF 页，且不再把索引格说成版式复刻。"""
    from k3ii.ui import realscreen as R
    assert "印刷 p.10" in R.CAPTION and "PDF p.12" in R.CAPTION
    assert "印刷 p.12" in R.CAPTION_PANEL and "PDF p.14" in R.CAPTION_PANEL
    assert "A 模式" in R.CAPTION_PANEL and "近似复刻" in R.CAPTION_PANEL and "24/28" in R.CAPTION_PANEL
    assert "字段索引格" not in R.CAPTION_PANEL and "非手册版面" not in R.CAPTION_PANEL
    src = R.RealStatusSource(tmp_path / "x.png")
    info = src.capture()["info"]
    assert "印刷 p.10" in info["source"] and "PDF p.12" in info["source"]
    # m56 补：四页 SOURCES 都双标（panel/select/liveview）
    assert src.handle_key("KEY8F") is True
    info = src.capture()["info"]
    assert "印刷 p.12" in info["source"] and "PDF p.14" in info["source"]
    assert src.handle_key("KEY8F") is True
    info = src.capture()["info"]
    assert "印刷 p.13" in info["source"] and "PDF p.15" in info["source"]
    assert src.handle_key("LIVE") is True
    info = src.capture()["info"]
    assert "印刷 p.11" in info["source"] and "PDF p.13" in info["source"]
    assert src.handle_key("LIVE") is True and src.page == "select"


def test_info_select_screen_renders_manual_options():
    """m49：第三屏（取景器 4 选项版）——原文 golden、480×320、确定性；只显示、无选择实现。"""
    from k3ii.ui.realscreen import (INFO_SELECT_VIEWFINDER, INFO_SELECT_LIVEVIEW,
                                    W, H, render_info_select)
    # 手册 印刷 p.13（PDF p.15）原文（txt 1002–1045）：取景器 4 项 / Live View 2 项
    assert INFO_SELECT_VIEWFINDER == ("Status Screen", "Electronic Level",
                                      "Display Off", "Electronic Compass")
    assert INFO_SELECT_LIVEVIEW == ("Standard Information Display", "No Information Display")
    assert len(INFO_SELECT_VIEWFINDER) == 4 and len(INFO_SELECT_LIVEVIEW) == 2
    im = render_info_select()
    assert im.size == (W, H) == (480, 320) and im.mode == "RGB"
    # 确定性（两次渲染逐字节相同）且不是空图
    im2 = render_info_select()
    assert im.tobytes() == im2.tobytes()
    assert im.getbbox() is not None


# ---- m50：Live View（手册 PDF p.13 / 印刷 p.11）----------------------------
LIVEVIEW_26_GOLDEN = (
    "Exposure Mode", "Flash Mode", "Drive Mode", "White Balance", "Custom Image",
    "Digital Filter/HDR Capture/Pixel Shift Resolution", "Wireless LAN status",
    "GPS positioning status", "AE Metering", "Shake Reduction/Horizon Correction/Movie SR",
    "Battery level", "Temperature warning", "Electronic Level (horizontal tilt)",
    "Electronic Level (vertical tilt)", "Histogram", "EV Compensation", "EV bar scale",
    "Operation guide", "AE Lock", "Shutter speed", "Aperture value", "Sensitivity",
    "File Format", "Card slot number in use", "Image storage capacity",
    "Face detection frame (when [Contrast AF] is set to [Face Detection])",
)


def test_liveview_items_and_example_are_manual_text():
    from k3ii.ui.realscreen import LIVEVIEW_ITEMS, LIVEVIEW_EXAMPLE, CAPTION_LIVEVIEW
    assert len(LIVEVIEW_ITEMS) == 26
    assert LIVEVIEW_ITEMS == LIVEVIEW_26_GOLDEN
    # 手册 PDF p.13 示例值（示意，不是机内状态）
    assert LIVEVIEW_EXAMPLE["exposure_mode"] == "P"
    assert LIVEVIEW_EXAMPLE["wb"] == "AWB"
    assert LIVEVIEW_EXAMPLE["filter"] == "HDR AUTO"
    assert LIVEVIEW_EXAMPLE["shutter"] == "1/2000"
    assert LIVEVIEW_EXAMPLE["aperture"] == "F2.8"
    assert LIVEVIEW_EXAMPLE["iso"] == "1600"
    assert LIVEVIEW_EXAMPLE["capacity"] == "99999"
    assert LIVEVIEW_EXAMPLE["ev"] == "+1.7EV"
    assert LIVEVIEW_EXAMPLE["ev_bar"] == "±0EV"
    assert LIVEVIEW_EXAMPLE["format"] == "RAW"
    assert "印刷 p.11" in CAPTION_LIVEVIEW and "PDF p.13" in CAPTION_LIVEVIEW
    assert "占位" in CAPTION_LIVEVIEW and "非固件像素" in CAPTION_LIVEVIEW


def test_liveview_screen_renders_and_live_key_toggles(tmp_path):
    from k3ii.ui.realscreen import (RealStatusSource, CAPTION, CAPTION_PANEL,
                                    CAPTION_SELECT, CAPTION_LIVEVIEW, render_liveview, W, H)
    im = render_liveview()
    assert im.size == (W, H) == (480, 320) and im.mode == "RGB"
    im2 = render_liveview()
    assert im.tobytes() == im2.tobytes()
    assert im.getbbox() is not None
    src = RealStatusSource(tmp_path / "rs.png")
    assert src.handle_key("LIVE") is True            # 宿主演示入口（不是真机 K 键）
    assert src.page == "liveview" and src.caption == CAPTION_LIVEVIEW
    assert "Live View" in src.caption and "占位" in src.caption
    cap = src.capture()
    assert cap["info"]["page"] == "liveview"
    assert cap["info"]["live_view_placeholder"] is True
    assert cap["info"]["fields"] == 26
    assert "印刷 p.11" in cap["info"]["source"] and "PDF p.13" in cap["info"]["source"]
    # Live View 页：KEY8F 不动作（三态循环只在 status/panel/select）；其它键也不动作
    assert src.handle_key("KEY8F") is False and src.page == "liveview"
    for k in ("AF", "S1", "S2", "KEY91", "4WU", "4WOK"):
        assert src.handle_key(k) is False and src.page == "liveview"
    # v34：Live View 也可进宿主演示菜单，MENU 再按回 Live View。
    assert src.handle_key("KEY90") is True and src.page == "menu"
    assert src.handle_key("KEY90") is True and src.page == "liveview"
    assert src.handle_key("LIVE") is True            # 再按 LIVE 退出，回到进入前的页
    assert src.page == "status" and src.caption == CAPTION
    # 从 panel 进 → 退出回 panel（保留原页）
    assert src.handle_key("KEY8F") is True and src.page == "panel"
    assert src.handle_key("LIVE") is True and src.page == "liveview"
    assert src.handle_key("LIVE") is True and src.page == "panel"
    assert src.caption == CAPTION_PANEL
    # m56 补测：select → LIVE → select 也保留原页（_before_live 对 select 同样正确）
    assert src.handle_key("KEY8F") is True and src.page == "select"
    assert src.handle_key("LIVE") is True and src.page == "liveview"
    assert src.handle_key("LIVE") is True and src.page == "select"
    assert src.caption == CAPTION_SELECT


def test_run_ui_wires_real_key_order_for_realscreen():
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "run_ui.py").read_text(encoding="utf-8")
    assert "REALSCREEN_KEY_ORDER" in text
    assert '"key_order": REALSCREEN_KEY_ORDER' in text
    assert '"main_size": (1034, 1293)' in text, "v34.1：realscreen 固定主窗 client 尺寸，防 Tk 按文案 reqwidth 反复缩放"
    assert "Playback" in text and "PLAY" in text
    from k3ii.ui import keylabels as KL
    # m60/v34：13 键 2 行（7+6）= 6 直读 + LIVE + PLAY + 4WU/4WD/4WL/4WR/4WOK（后两键给宿主菜单上下选）
    assert KL.REALSCREEN_KEY_ORDER == KL.KEY_ORDER + ("LIVE", "PLAY", "4WU", "4WD", "4WL", "4WR", "4WOK")
    assert len(KL.REALSCREEN_KEY_ORDER) == 13
    assert "PLAY" not in KL.MATRIX_LABELS and "PLAY" not in KL.KEY_LABELS, "PLAY 是宿主演示键，不是固件键名"
    for n in ("4WU", "4WD", "4WL", "4WR", "4WOK"):
        assert n in KL.MATRIX_LABELS, n
    from k3ii.ui.layout import grid_rects
    rects = grid_rects(13, (0, 0, 640, 132), columns=7, gap=6, pad=6)
    assert len(rects) == 13
    assert rects[0][1] == rects[6][1] and rects[7][1] == rects[12][1] and rects[0][1] != rects[7][1]
    assert all(x + w <= 640 and y + h <= 132 for (x, y, w, h) in rects)

    # ---- m71：TkApp 按键分发接线（无 Tk 根窗口；_submit 同步执行 stub）----
    from k3ii.ui.app import TkApp
    from k3ii.ui.input import DIRECT_KEY_MODES

    class _Bridge:
        def __init__(self):
            self.matrix = []
            self.taps = []
        def tap_matrix(self, name):
            self.matrix.append(name)
            return {"name": name, "group": 0, "bit": 0, "mask": 1,
                    "down": {"press": 1}, "up": {"release": 1}}
        def tap(self, name, mode):
            self.taps.append((name, mode))
            return {"name": name, "up_status": [0] * 13, "down_bit": 0, "up_bit": 0}

    class _Screen:
        def __init__(self):
            self.keys = []
        def handle_key(self, name):
            self.keys.append(name)
            return True

    def make_app():
        a = TkApp.__new__(TkApp)
        a.bridge = _Bridge()
        a.screen = _Screen()
        a._closed = False
        a._pending_shutter = False
        a._dial_ticks = 0
        a._set_status = lambda *args, **kwargs: None
        a.capture = lambda *args, **kwargs: None
        a._draw_dial = lambda: None
        pending = []
        a._submit = lambda fn, on_done: pending.append((fn, on_done))
        return a, pending

    a, pending = make_app()
    for name in ("LIVE", "4WL", "4WR", "4WOK"):
        a._press_key(name)
        fn, on_done = pending.pop(0)
        on_done(fn())
    assert a.bridge.matrix == ["LIVE", "4WL", "4WR", "4WOK"]
    assert a.bridge.taps == [] and a.screen.keys == ["LIVE", "4WL", "4WR", "4WOK"]

    a, pending = make_app()
    for name in ("S1", "KEY91"):
        a._press_key(name)
        fn, on_done = pending.pop(0)
        on_done(fn())
    assert a.bridge.taps == [("S1", 3), ("KEY91", 2)]
    assert a.bridge.taps == [(n, DIRECT_KEY_MODES[n]) for n in ("S1", "KEY91")]
    assert a.bridge.matrix == [] and a.screen.keys == ["S1", "KEY91"]

    a, pending = make_app()
    for name in ("AF", "S2", "KEY8F", "KEY90", "PLAY"):
        a._press_key(name)
    assert pending == [] and a.bridge.matrix == [] and a.bridge.taps == []
    assert a.screen.keys == ["AF", "S2", "KEY8F", "KEY90", "PLAY"]

    # 矩阵采样结果：必须 press_ok 且 release_ok 才驱动 handle_key（否则静默 no-op）
    a, pending = make_app()
    a._on_matrix_tap({"name": "LIVE", "mask": 1, "down": {"press": 1}, "up": {"release": 0}})
    a._on_matrix_tap({"name": "LIVE", "mask": 1, "down": {"press": 0}, "up": {"release": 1}})
    assert a.screen.keys == []
    a._on_matrix_tap({"name": "LIVE", "mask": 1, "down": {"press": 1}, "up": {"release": 1}})
    assert a.screen.keys == ["LIVE"]


def test_wrap_label_keeps_full_manual_names_within_cell():
    """m52/m56：Control Panel 索引格不截短 —— 28 项原文折成 ≤3 行 × ≤23 字符、不丢字、像素宽 ≤100px。"""
    from PIL import Image, ImageDraw
    from k3ii.ui.realscreen import PANEL_ITEMS, W, H, _font, render_panel, wrap_label
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    f7 = _font(7)
    if not isinstance(getattr(f7, "path", None), str):
        # m70（review N-1）：Pillow fallback（BytesIO）宽度不适用；不再静默 PASS，显式 skip。
        import pytest
        pytest.skip("无 Windows 字体（fallback）；Control Panel 100px 版式未验证")
    for name in PANEL_ITEMS:
        lines = wrap_label(name, 23)
        assert 1 <= len(lines) <= 3, (name, lines)
        assert all(len(ln) <= 23 for ln in lines), (name, lines)
        assert "".join(lines).replace(" ", "") == name.replace(" ", ""), (name, lines)
        # m56：在当前字体下像素宽必须放进格内可用宽度（x+13 → 格右缘 114，留余量 → ≤100px）
        # m70：到这里的 f7 必是真 Windows 字体（fallback 已在开头 pytest.skip）。
        assert max(d.textlength(ln, font=f7) for ln in lines) <= 100, (name, lines)
    # 最长的两项确实需要折行（不是靠截断）
    assert len(wrap_label("JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels", 23)) >= 2
    assert len(wrap_label("Number of recordable still pictures/Movie recordable time", 23)) >= 2
    # 画面确实能渲染（不是只测纯函数）
    assert render_panel().size == (W, H) == (480, 320)


PANEL_A_INK_FLOORS = {1: 400, 2: 400, 3: 70, 4: 200, 5: 500, 6: 70, 7: 70, 8: 60, 9: 70, 10: 80,
                      11: 80, 12: 80, 13: 40, 14: 80, 15: 60, 16: 80, 17: 45, 18: 70,
                      19: 100, 20: 100, 21: 60, 22: 80, 27: 500, 28: 30}


PANEL_A_RECTS_GOLDEN = {
    1: (14, 6, 310, 30), 2: (14, 30, 310, 56), 3: (332, 6, 370, 56),
    4: (372, 6, 469, 56), 5: (10, 64, 284, 106), 6: (289, 64, 377, 106),
    7: (382, 64, 470, 106), 8: (10, 110, 98, 158), 9: (103, 110, 191, 158),
    10: (196, 110, 284, 158), 11: (289, 110, 377, 158), 12: (382, 110, 470, 158),
    13: (10, 162, 98, 210), 14: (103, 162, 191, 210), 15: (196, 162, 284, 210),
    16: (289, 162, 377, 210), 17: (382, 162, 470, 210), 18: (10, 214, 98, 262),
    19: (103, 214, 191, 262), 20: (196, 214, 284, 262), 21: (289, 214, 377, 262),
    22: (382, 214, 470, 262), 27: (10, 266, 377, 304), 28: (382, 266, 470, 304),
}


PANEL_A_TEXT_GOLDEN = (  # m74：31 次 _text 调用（顺序/字段归属/坐标/字号/颜色/锚点）；17/28 无文字
    (1, "ISO AUTO Setting", (16, 8), 19, "TEXT", "la"),
    (2, "Adjustment Range", (16, 31), 19, "TEXT", "la"),
    (3, "1", (357, 18), 11, "TEXT", "mm"),
    (3, "2", (357, 42), 11, "TEXT", "mm"),
    (4, "12345", (466, 8), 16, "TEXT", "ra"),
    (4, "12345", (466, 32), 16, "TEXT", "ra"),
    (5, "ISO", (18, 68), 7, "DIM", "la"),
    (5, "AUTO", (18, 80), 7, "DIM", "la"),
    (5, "100-3200", (60, 85), 27, "TEXT", "lm"),
    (6, "AUTO", (331, 84), 11, "TEXT", "lm"),
    (7, "AUTO", (423, 84), 11, "TEXT", "lm"),
    (8, "OFF", (41, 134), 12, "TEXT", "lm"),
    (9, "HDR", (147, 118), 9, "DIM", "ma"),
    (9, "OFF", (147, 131), 12, "TEXT", "ma"),
    (10, "OFF", (228, 134), 12, "TEXT", "lm"),
    (11, "ISONR", (333, 118), 9, "DIM", "ma"),
    (11, "AUTO", (333, 131), 9, "TEXT", "ma"),
    (12, "NR", (412, 120), 9, "DIM", "lm"),
    (12, "AUTO", (412, 135), 9, "TEXT", "lm"),
    (13, "OFF", (41, 185), 12, "TEXT", "lm"),
    (14, "OFF", (133, 185), 12, "TEXT", "lm"),
    (15, "ON", (239, 185), 12, "TEXT", "lm"),
    (16, "AF.S", (302, 185), 17, "TEXT", "lm"),
    (18, "1", (45, 229), 10, "TEXT", "mm"),
    (18, "2", (45, 250), 10, "TEXT", "mm"),
    (19, "JPEG", (112, 236), 17, "TEXT", "lm"),
    (20, "L", (205, 227), 26, "TEXT", "lm"),
    (21, "SR", (300, 236), 13, "TEXT", "lm"),
    (21, "ON", (325, 237), 9, "TEXT", "lm"),
    (22, "OFF", (420, 237), 12, "TEXT", "lm"),
    (27, "05/05/2015  10:30 AM", (16, 279), 20, "TEXT", "lm"),
)

PANEL_LV_INK_FLOORS = {1: 400, 2: 400, 3: 70, 4: 200, 5: 500, 6: 70, 7: 70, 8: 60, 9: 70, 10: 80,
                      11: 80, 12: 80, 13: 40, 14: 80, 15: 60, 16: 60, 17: 70, 18: 70,
                      19: 100, 20: 100, 21: 60, 22: 80, 27: 500, 28: 30}
PANEL_C_INK_FLOORS = {1: 400, 2: 300, 3: 70, 4: 250, 23: 110, 6: 70, 7: 75, 8: 60, 9: 70,
                      16: 60, 17: 70, 15: 60, 24: 70, 25: 80, 18: 45, 20: 140,
                      26: 80, 21: 60, 27: 500, 28: 75}
PANEL_C_RECTS_GOLDEN = {
    1: (14, 6, 310, 30), 2: (14, 30, 310, 56), 3: (332, 6, 370, 56), 4: (372, 6, 469, 56),
    23: (10, 64, 98, 112), 6: (103, 64, 191, 112), 7: (196, 64, 284, 112),
    8: (289, 64, 377, 112), 9: (382, 64, 470, 112),
    16: (10, 116, 98, 164), 17: (103, 116, 191, 164), 15: (196, 116, 284, 164),
    24: (289, 116, 377, 164), 25: (382, 116, 470, 164),
    18: (10, 168, 98, 216), 20: (103, 168, 191, 216), 26: (196, 168, 284, 216),
    21: (289, 168, 377, 216),
    27: (10, 266, 377, 304), 28: (382, 266, 470, 304),
}
PANEL_LV_TEXT_GOLDEN = (  # 32 次 _text 调用：A 去掉 #16 AF.S，换成 #17 PEAK/OFF（#16/#17 内容不同）
    (1, "ISO AUTO Setting", (16, 8), 19, "TEXT", "la"),
    (2, "Adjustment Range", (16, 31), 19, "TEXT", "la"),
    (3, "1", (357, 18), 11, "TEXT", "mm"),
    (3, "2", (357, 42), 11, "TEXT", "mm"),
    (4, "12345", (466, 8), 16, "TEXT", "ra"),
    (4, "12345", (466, 32), 16, "TEXT", "ra"),
    (5, "ISO", (18, 68), 7, "DIM", "la"),
    (5, "AUTO", (18, 80), 7, "DIM", "la"),
    (5, "100-3200", (60, 85), 27, "TEXT", "lm"),
    (6, "AUTO", (331, 84), 11, "TEXT", "lm"),
    (7, "AUTO", (423, 84), 11, "TEXT", "lm"),
    (8, "OFF", (41, 134), 12, "TEXT", "lm"),
    (9, "HDR", (147, 118), 9, "DIM", "ma"),
    (9, "OFF", (147, 131), 12, "TEXT", "ma"),
    (10, "OFF", (228, 134), 12, "TEXT", "lm"),
    (11, "ISONR", (333, 118), 9, "DIM", "ma"),
    (11, "AUTO", (333, 131), 9, "TEXT", "ma"),
    (12, "NR", (412, 120), 9, "DIM", "lm"),
    (12, "AUTO", (412, 135), 9, "TEXT", "lm"),
    (13, "OFF", (41, 185), 12, "TEXT", "lm"),
    (14, "OFF", (133, 185), 12, "TEXT", "lm"),
    (15, "ON", (239, 185), 12, "TEXT", "lm"),
    (17, "PEAK", (426, 170), 9, "DIM", "ma"),
    (17, "OFF", (426, 183), 12, "TEXT", "ma"),
    (18, "1", (45, 229), 10, "TEXT", "mm"),
    (18, "2", (45, 250), 10, "TEXT", "mm"),
    (19, "JPEG", (112, 236), 17, "TEXT", "lm"),
    (20, "L", (205, 227), 26, "TEXT", "lm"),
    (21, "SR", (300, 236), 13, "TEXT", "lm"),
    (21, "ON", (325, 237), 9, "TEXT", "lm"),
    (22, "OFF", (420, 237), 12, "TEXT", "lm"),
    (27, "05/05/2015  10:30 AM", (16, 279), 20, "TEXT", "lm"),
)
PANEL_C_TEXT_GOLDEN = (  # 23 次 _text 调用（C：20/28 字段；16 人脸/28 飞机无文字）
    (1, "Exposure Setting", (16, 8), 19, "TEXT", "la"),
    (2, "Program AE", (16, 31), 19, "TEXT", "la"),
    (3, "1", (357, 18), 11, "TEXT", "mm"),
    (3, "2", (357, 42), 11, "TEXT", "mm"),
    (4, "1:23'45\"", (466, 8), 16, "TEXT", "ra"),
    (4, "1:23'45\"", (466, 32), 16, "TEXT", "ra"),
    (23, "P", (56, 88), 22, "TEXT", "lm"),
    (6, "AUTO", (145, 88), 11, "TEXT", "lm"),
    (7, "AUTO", (237, 88), 11, "TEXT", "lm"),
    (8, "OFF", (319, 88), 12, "TEXT", "lm"),
    (9, "HDR", (426, 77), 9, "DIM", "ma"),
    (9, "OFF", (426, 90), 12, "TEXT", "ma"),
    (17, "PEAK", (147, 128), 9, "DIM", "ma"),
    (17, "OFF", (147, 141), 12, "TEXT", "ma"),
    (15, "ON", (239, 140), 12, "TEXT", "lm"),
    (24, "10", (326, 140), 17, "TEXT", "lm"),
    (25, "10", (430, 140), 17, "TEXT", "lm"),
    (18, "1", (45, 183), 10, "TEXT", "mm"),
    (20, "FHD", (143, 191), 17, "TEXT", "mm"),
    (26, "30p", (206, 192), 17, "TEXT", "lm"),
    (21, "SR", (300, 190), 13, "TEXT", "lm"),
    (21, "ON", (325, 191), 9, "TEXT", "lm"),
    (27, "05/05/2015  10:30 AM", (16, 279), 20, "TEXT", "lm"),
)

def test_panel_a_mode_layout_and_ink_guards(monkeypatch):
    """m73/m74：Control Panel A 模式 24/28 字段版式/边界/24 ink guard/#5 高亮/31 次文字归属与 bbox 适框（手册 印刷 p.12/PDF p.14）。"""
    from k3ii.ui.realscreen import (render_panel, PANEL_A_IDS, PANEL_A_OMITTED_IDS,
                                    PANEL_A_SELECTED_ID, PANEL_A_FIELD_RECTS,
                                    CAPTION_PANEL, BG, TEXT, EDGE, DIM, _font)
    from k3ii.ui import realscreen as _R
    if not isinstance(getattr(_font(7), "path", None), str):
        import pytest
        pytest.skip("无 Windows 字体（fallback）；A 模式 24/28 版式未验证")
    _seen = []
    _orig_text = _R._text
    def _spy(d, xy, s, size=14, fill=_R.TEXT, anchor="la"):
        _s = str(s)
        _bb = tuple(d.textbbox(tuple(xy), _s, font=_R._font(size), anchor=anchor))
        _seen.append({"xy": tuple(xy), "s": _s, "size": size,
                      "fill": tuple(fill), "anchor": anchor, "bbox": _bb})
        return _orig_text(d, xy, s, size, fill, anchor)
    monkeypatch.setattr(_R, "_text", _spy)
    assert PANEL_A_IDS == tuple(range(1, 23)) + (27, 28) and len(PANEL_A_IDS) == 24
    assert PANEL_A_OMITTED_IDS == (23, 24, 25, 26)
    assert set(PANEL_A_IDS) | set(PANEL_A_OMITTED_IDS) == set(range(1, 29))
    assert not (set(PANEL_A_IDS) & set(PANEL_A_OMITTED_IDS))
    assert PANEL_A_SELECTED_ID == 5 and set(PANEL_A_FIELD_RECTS) == set(PANEL_A_IDS)
    assert PANEL_A_FIELD_RECTS == PANEL_A_RECTS_GOLDEN   # 独立 golden（不是从实现 dict 自证）
    im = _R.render_panel()
    monkeypatch.setattr(_R, "_text", _orig_text)   # 之后确定性复渲染不再污染捕获
    assert im.size == (480, 320) and im.mode == "RGB"
    assert im.tobytes() == render_panel().tobytes()
    # m74：逐字段文字 golden——31 次调用顺序/字段/坐标/字号/颜色/锚点，且每处 bbox 必须在本字段 rect 内
    assert len(_seen) == len(PANEL_A_TEXT_GOLDEN) == 31
    _tones = {"TEXT": tuple(TEXT), "DIM": tuple(DIM)}
    for n, (rec, (fid, want, xy, size, tone, anchor)) in enumerate(zip(_seen, PANEL_A_TEXT_GOLDEN), 1):
        assert rec["s"] == want and rec["xy"] == xy and rec["size"] == size and rec["anchor"] == anchor, (n, rec)
        assert rec["fill"] == _tones[tone], (n, rec, tone)
        x0, y0, x1, y1 = PANEL_A_FIELD_RECTS[fid]
        bx0, by0, bx1, by1 = rec["bbox"]
        assert x0 <= bx0 < bx1 <= x1 and y0 <= by0 < by1 <= y1, (n, fid, rec["bbox"], PANEL_A_FIELD_RECTS[fid])
    assert {r[0] for r in PANEL_A_TEXT_GOLDEN} == set(PANEL_A_IDS) - {17, 28}  # 17/28 仅图形无字
    # 值文字 golden（捕获 _text 调用；不是 OCR）：抓 JPEG→RAW / 100-3200→200-6400 / AF.S→AF.C
    _texts = [r["s"] for r in _seen]
    for must in ("ISO AUTO Setting", "Adjustment Range", "100-3200", "HDR", "ISONR", "NR",
                 "AF.S", "JPEG", "SR", "05/05/2015  10:30 AM"):
        assert must in _texts, (must, _texts)
    assert "200-6400" not in _texts and "AF.C" not in _texts and "RAW" not in _texts
    # 独立 golden：当前整图 PNG sha256[:12]（与 docs/images/k3ii-realscreen-panel.png 一致）
    import hashlib, io
    _b = io.BytesIO(); im.save(_b, "PNG")
    assert hashlib.sha256(_b.getvalue()).hexdigest()[:12] == "e0759a4e8bcd"

    def ink(box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20) if max(col) >= 60)

    ids = list(PANEL_A_FIELD_RECTS)
    rects = PANEL_A_FIELD_RECTS
    for i in ids:
        x0, y0, x1, y1 = rects[i]
        assert 10 <= x0 < x1 <= 470 and 4 <= y0 < y1 <= 304, (i, rects[i])
    for ai in range(len(ids)):
        for bi in range(ai + 1, len(ids)):
            a, b = rects[ids[ai]], rects[ids[bi]]
            iw = min(a[2], b[2]) - max(a[0], b[0])
            ih = min(a[3], b[3]) - max(a[1], b[1])
            assert iw <= 0 or ih <= 0, (ids[ai], ids[bi], iw, ih)
    for band in ((0, 0, 10, 320), (471, 0, 480, 320), (0, 0, 480, 4), (0, 305, 480, 320)):
        assert ink(band) == 0, ("outside A panel", band, ink(band))
    for i in PANEL_A_IDS:
        x0, y0, x1, y1 = rects[i]
        got = ink((x0 + 3, y0 + 3, x1 - 3, y1 - 3))
        assert got >= PANEL_A_INK_FLOORS[i], (i, got, PANEL_A_INK_FLOORS[i])
    assert im.getpixel((147, 64)) == tuple(TEXT)   # #5 选中高亮顶边
    assert im.getpixel((333, 64)) == tuple(EDGE)   # #6 普通格顶边
    assert "A 模式" in CAPTION_PANEL and "近似复刻" in CAPTION_PANEL
    assert "24/28" in CAPTION_PANEL and "23–26" in CAPTION_PANEL
    assert "字段索引格" not in CAPTION_PANEL and "非手册版面" not in CAPTION_PANEL


def _capture_panel_render(monkeypatch, render_fn):
    """m76：捕获一次 panel 渲染的全部 _text 调用（xy/s/size/fill/anchor/bbox），渲染后恢复。"""
    from k3ii.ui import realscreen as _R
    seen = []
    orig = _R._text
    def spy(d, xy, s, size=14, fill=_R.TEXT, anchor="la"):
        _s = str(s)
        bb = tuple(d.textbbox(tuple(xy), _s, font=_R._font(size), anchor=anchor))
        seen.append({"xy": tuple(xy), "s": _s, "size": size,
                     "fill": tuple(fill), "anchor": anchor, "bbox": bb})
        return orig(d, xy, s, size, fill, anchor)
    monkeypatch.setattr(_R, "_text", spy)
    im = render_fn()
    monkeypatch.setattr(_R, "_text", orig)
    return im, seen


def _assert_text_golden(seen, golden, rects):
    """逐条验证 (field_id, 文字, 坐标, 字号, 色调, 锚点)；bbox 必须落在所属 field rect 内。"""
    from k3ii.ui.realscreen import TEXT, DIM
    tones = {"TEXT": tuple(TEXT), "DIM": tuple(DIM)}
    assert len(seen) == len(golden), (len(seen), len(golden))
    for n, (rec, (fid, want, xy, size, tone, anchor)) in enumerate(zip(seen, golden), 1):
        assert rec["s"] == want and rec["xy"] == xy and rec["size"] == size and rec["anchor"] == anchor, (n, rec)
        assert rec["fill"] == tones[tone], (n, rec, tone)
        x0, y0, x1, y1 = rects[fid]
        bx0, by0, bx1, by1 = rec["bbox"]
        assert x0 <= bx0 < bx1 <= x1 and y0 <= by0 < by1 <= y1, (n, fid, rec["bbox"], rects[fid])


def test_panel_lv_mode_layout_text_and_ink_guards(monkeypatch):
    """m76：Live View 拍摄面板 24/28 字段——同 A 布局，仅 #16 人脸/角括、#17 PEAK/OFF；32 文字/bbox/ink goldens。"""
    import hashlib, io
    from k3ii.ui.realscreen import (render_panel, render_panel_lv, PANEL_LV_IDS, PANEL_LV_OMITTED_IDS,
                                    PANEL_LV_SELECTED_ID, PANEL_LV_FIELD_RECTS, CAPTION_PANEL_LV,
                                    PANEL_A_IDS, TEXT, EDGE, _font)
    if not isinstance(getattr(_font(7), "path", None), str):
        import pytest
        pytest.skip("无 Windows 字体（fallback）；LV 24/28 版式未验证")
    assert PANEL_LV_IDS == PANEL_A_IDS == tuple(range(1, 23)) + (27, 28) and len(PANEL_LV_IDS) == 24
    assert PANEL_LV_OMITTED_IDS == (23, 24, 25, 26) and PANEL_LV_SELECTED_ID == 5
    assert PANEL_LV_FIELD_RECTS == PANEL_A_RECTS_GOLDEN   # 与 A 同布局独立 golden
    im, seen = _capture_panel_render(monkeypatch, render_panel_lv)
    assert im.size == (480, 320) and im.mode == "RGB"
    assert im.tobytes() == render_panel_lv().tobytes()
    assert im.tobytes() != render_panel().tobytes()
    _assert_text_golden(seen, PANEL_LV_TEXT_GOLDEN, PANEL_LV_FIELD_RECTS)
    assert {r[0] for r in PANEL_LV_TEXT_GOLDEN} == set(PANEL_LV_IDS) - {16, 28}
    texts = [r["s"] for r in seen]
    assert "AF.S" not in texts and "PEAK" in texts and "OFF" in texts
    _b = io.BytesIO(); im.save(_b, "PNG")
    assert hashlib.sha256(_b.getvalue()).hexdigest()[:12] == "dcf0486b6de0"

    def ink(box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20) if max(col) >= 60)
    for band in ((0, 0, 10, 320), (471, 0, 480, 320), (0, 0, 480, 4), (0, 305, 480, 320)):
        assert ink(band) == 0, (band, ink(band))
    for i in PANEL_LV_IDS:
        x0, y0, x1, y1 = PANEL_LV_FIELD_RECTS[i]
        got = ink((x0 + 3, y0 + 3, x1 - 3, y1 - 3))
        assert got >= PANEL_LV_INK_FLOORS[i], (i, got, PANEL_LV_INK_FLOORS[i])
    assert im.getpixel((147, 64)) == tuple(TEXT)   # #5 仍选中高亮
    assert im.getpixel((333, 64)) == tuple(EDGE)   # #6 普通顶边
    assert "Live View" in CAPTION_PANEL_LV and "24/28" in CAPTION_PANEL_LV
    assert "4WL/4WR" in CAPTION_PANEL_LV and "宿主演示" in CAPTION_PANEL_LV


def test_panel_c_mode_layout_text_and_ink_guards(monkeypatch):
    """m76：C 模式面板 20/28 字段——3 行×5 列（第 3 行第 5 格空），无宽值行，#23 选中；23 文字/20 ink goldens。"""
    import hashlib, io
    from PIL import Image, ImageDraw
    from k3ii.ui.realscreen import (render_panel, render_panel_lv, render_panel_c, PANEL_C_IDS,
                                    PANEL_C_OMITTED_IDS, PANEL_C_SELECTED_ID, PANEL_C_FIELD_RECTS,
                                    CAPTION_PANEL_C, BG, TEXT, EDGE, PANEL, _font)
    if not isinstance(getattr(_font(7), "path", None), str):
        import pytest
        pytest.skip("无 Windows 字体（fallback）；C 20/28 版式未验证")
    assert PANEL_C_IDS == (1, 2, 3, 4, 6, 7, 8, 9, 15, 16, 17, 18, 20, 21, 23, 24, 25, 26, 27, 28)
    assert PANEL_C_OMITTED_IDS == (5, 10, 11, 12, 13, 14, 19, 22)
    assert len(PANEL_C_IDS) == 20 and len(PANEL_C_OMITTED_IDS) == 8
    assert set(PANEL_C_IDS) | set(PANEL_C_OMITTED_IDS) == set(range(1, 29))
    assert not (set(PANEL_C_IDS) & set(PANEL_C_OMITTED_IDS))
    assert PANEL_C_SELECTED_ID == 23
    assert PANEL_C_FIELD_RECTS == PANEL_C_RECTS_GOLDEN
    im, seen = _capture_panel_render(monkeypatch, render_panel_c)
    assert im.size == (480, 320) and im.mode == "RGB"
    assert im.tobytes() == render_panel_c().tobytes()
    assert im.tobytes() not in (render_panel().tobytes(), render_panel_lv().tobytes())
    _assert_text_golden(seen, PANEL_C_TEXT_GOLDEN, PANEL_C_FIELD_RECTS)
    assert {r[0] for r in PANEL_C_TEXT_GOLDEN} == set(PANEL_C_IDS) - {16, 28}
    texts = [r["s"] for r in seen]
    assert not ({"JPEG", "AF.S", "ISO AUTO Setting", "100-3200", "12345"} & set(texts))
    assert {"Exposure Setting", "Program AE", "1:23'45\"", "P", "FHD", "30p", "PEAK"} <= set(texts)
    _b = io.BytesIO(); im.save(_b, "PNG")
    assert hashlib.sha256(_b.getvalue()).hexdigest()[:12] == "acf18b8f0e38"

    def ink(box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20) if max(col) >= 60)
    for band in ((0, 0, 10, 320), (471, 0, 480, 320), (0, 0, 480, 4), (0, 305, 480, 320)):
        assert ink(band) == 0, (band, ink(band))
    # C 第 3 行第 5 列（382..470,168..216）与 216..266 空白带：不得有 ink；所有非 BG 像素都在 20 个 field rect 并集内
    assert ink((382, 168, 470, 216)) == 0
    assert ink((10, 218, 470, 264)) == 0
    mask = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(mask)
    for r in PANEL_C_FIELD_RECTS.values():
        md.rectangle(r, fill=255)
    pix, msk = im.load(), mask.load()
    leaked = sum(1 for yy in range(320) for xx in range(480)
                 if not msk[xx, yy] and pix[xx, yy] != tuple(BG))
    assert leaked == 0, leaked
    for i in PANEL_C_IDS:
        x0, y0, x1, y1 = PANEL_C_FIELD_RECTS[i]
        got = ink((x0 + 3, y0 + 3, x1 - 3, y1 - 3))
        assert got >= PANEL_C_INK_FLOORS[i], (i, got, PANEL_C_INK_FLOORS[i])
    assert im.getpixel((54, 64)) == tuple(TEXT) and im.getpixel((54, 66)) == (40, 40, 40)   # #23 选中高亮
    assert im.getpixel((147, 64)) == tuple(EDGE) and im.getpixel((147, 66)) == tuple(PANEL)  # #6 普通
    assert "C 模式" in CAPTION_PANEL_C and "20/28" in CAPTION_PANEL_C
    assert "4WL/4WR" in CAPTION_PANEL_C and "宿主演示" in CAPTION_PANEL_C


def test_panel_variants_switch_reset_and_info(tmp_path):
    """m76：仅 panel 页 4WL/4WR 循环 A→LV→C→A（宿主演示）；离开 panel 复位 A；DISP 三态/Playback 语义不变。"""
    from k3ii.ui.realscreen import (RealStatusSource, PANEL_ITEMS, PANEL_A_IDS, PANEL_C_IDS,
                                    CAPTION_PANEL, CAPTION_PANEL_LV, CAPTION_PANEL_C,
                                    CAPTION_SELECT, CAPTION_LIVEVIEW, CAPTION_PB_STD)
    src = RealStatusSource(tmp_path / "x.png")
    def info():
        return src.capture()["info"]
    assert src.page == "status" and src.panel_variant == "A"
    for k in ("4WL", "4WR"):
        assert src.handle_key(k) is False and src.page == "status"
    assert src.handle_key("KEY8F") is True
    assert src.page == "panel" and src.panel_variant == "A" and src.caption == CAPTION_PANEL
    i = info()
    assert i["page"] == "panel" and i["panel_variant"] == "A" and i["fields_drawn"] == 24
    assert i["fields_total"] == len(PANEL_ITEMS) == 28 and i["variant_key"] == "4WL/4WR (host demo)"
    assert i["example_values"] is True and i["source"] == "manual 印刷 p.12 (PDF p.14)"
    # 4WR 前进：A→LV→C→A
    assert src.handle_key("4WR") is True and src.panel_variant == "LV" and src.caption == CAPTION_PANEL_LV
    assert info()["panel_variant"] == "LV" and info()["fields_drawn"] == 24
    assert src.handle_key("4WR") is True and src.panel_variant == "C" and src.caption == CAPTION_PANEL_C
    assert info()["panel_variant"] == "C" and info()["fields_drawn"] == 20
    assert src.handle_key("4WR") is True and src.panel_variant == "A" and src.caption == CAPTION_PANEL
    # 4WL 后退：A→C→LV→A
    assert src.handle_key("4WL") is True and src.panel_variant == "C" and src.caption == CAPTION_PANEL_C
    assert src.handle_key("4WL") is True and src.panel_variant == "LV" and src.caption == CAPTION_PANEL_LV
    assert src.handle_key("4WL") is True and src.panel_variant == "A" and src.caption == CAPTION_PANEL
    # status/select/liveview 上 4WL/4WR 不动作；panel 上其它键不误切（KEY90 自 v34 起进宿主菜单，另测）。
    for k in ("KEY91", "4WOK", "AF", "S1", "S2", "4WU", "4WD"):
        assert src.handle_key(k) is False and src.page == "panel" and src.panel_variant == "A"
    # 离开 panel：DISP → select：caption/variant 复位
    assert src.handle_key("4WR") is True and src.panel_variant == "LV"
    assert src.handle_key("KEY8F") is True and src.page == "select" and src.caption == CAPTION_SELECT
    assert src.panel_variant == "A"
    assert src.handle_key("4WL") is False and src.handle_key("4WR") is False and src.page == "select"
    assert src.handle_key("KEY8F") is True and src.page == "status"   # select → status
    assert src.handle_key("KEY8F") is True and src.page == "panel" and src.panel_variant == "A"
    # LIVE 从 panel C 离开→liveview，回 panel 为 A
    assert src.handle_key("4WR") and src.handle_key("4WR") and src.panel_variant == "C"
    assert src.handle_key("LIVE") is True and src.page == "liveview" and src.caption == CAPTION_LIVEVIEW
    assert src.panel_variant == "A" and src.handle_key("4WL") is False and src.handle_key("4WR") is False
    assert src.handle_key("LIVE") is True and src.page == "panel" and src.panel_variant == "A"
    assert src.caption == CAPTION_PANEL
    # PLAY 从 panel C 离开→pb_std，回 panel 为 A（Playback 内 4WL/4WR 语义仍由旧测试覆盖）
    assert src.handle_key("4WR") and src.handle_key("4WR") and src.panel_variant == "C"
    assert src.handle_key("PLAY") is True and src.page == "pb_std" and src.caption == CAPTION_PB_STD
    assert src.panel_variant == "A"
    assert src.handle_key("PLAY") is True and src.page == "panel" and src.panel_variant == "A"
    assert src.caption == CAPTION_PANEL
    assert PANEL_A_IDS == tuple(range(1, 23)) + (27, 28) and len(PANEL_C_IDS) == 20



def test_status_drawn_field_coverage_is_honest():
    """m59：状态屏 26 项全部有近似图形/文字（STATUS_LIST_ONLY 空）—— m56 的 3 项缺口已补 #3/#21/#24。

    手册 印刷 p.10（PDF p.12）编号图：#2 AE Lock=顶栏星标、#3=星标后画板+斜笔、#21=右簇顶部取景框、
    #24=右簇右侧照片+六边徽记、#26=右下卡图标+2000、#11=EV 框左上小方框 ±。
    """
    from k3ii.ui.realscreen import STATUS_ITEMS, STATUS_LIST_ONLY
    assert STATUS_LIST_ONLY == ()
    drawn = [s for s in STATUS_ITEMS if s not in STATUS_LIST_ONLY]
    assert len(drawn) == len(STATUS_ITEMS) == 26
    for must in ("AE Lock", "Digital Filter/HDR Capture/Pixel Shift Resolution", "Drive Mode",
                 "Custom Image", "Flash Exposure Compensation", "Shake Reduction/Horizon Correction"):
        assert must in drawn, must
    assert any(s.startswith("Operation guide") for s in drawn)


# m70：Status 26 项逐项 ink 守卫（区域级粗证；坐标来自本机 render_status 实测）。
# ink = max(R,G,B) >= 60 的像素（排除 BG/PANEL/暗底）；阈值取实测值的 ~30–49%。
# 意义：把“STATUS_LIST_ONLY==() 空黑名单”换成 26 个可失败断言——删掉某项图元/文字，对应框即掉到阈值下。
# 局限：只证“该区域有亮像素”，不等于语义/逐像素；#14/#23 归位仍按可见 SPOT 内容。
STATUS_INK_GUARDS = (
    ((4, 0, 34, 34), 100),        # 1 Exposure Mode (P)
    ((76, 8, 98, 28), 30),        # 2 AE Lock (star)
    ((101, 4, 133, 28), 70),      # 3 Digital Filter/HDR/Pixel Shift
    ((345, 2, 376, 29), 40),      # 4 Wireless LAN
    ((378, 0, 409, 25), 50),      # 5 GPS
    ((411, 0, 439, 25), 40),      # 6 Shake Reduction
    ((449, 6, 476, 24), 90),      # 7 Battery
    ((19, 53, 45, 79), 25),       # 8 E-dial guide
    ((125, 38, 233, 94), 500),    # 9 Shutter speed
    ((125, 104, 233, 160), 300),  # 10 Aperture value
    ((248, 36, 268, 58), 40),     # 11 EV compensation icon
    ((270, 45, 442, 80), 80),     # 12 EV bar scale
    ((250, 104, 468, 160), 500),  # 13 Sensitivity
    ((335, 179, 386, 205), 100),  # 14 AE Metering (SPOT)
    ((114, 172, 203, 232), 150),  # 15 Focus Method (AF.S)
    ((24, 244, 38, 294), 20),     # 16 Card slot number (1/2)
    ((38, 242, 80, 296), 150),    # 17 File Format (RAW/JPEG)
    ((84, 242, 128, 292), 150),   # 18 Image storage capacity (12345 x2)
    ((188, 244, 240, 264), 60),   # 19 Flash Exposure Compensation (± +1.0)
    ((212, 272, 290, 288), 80),   # 20 White Balance fine-tuning (WB G1 A1)
    ((338, 160, 385, 186), 80),   # 21 Drive Mode (full badge bbox; ink 实测 197)
    ((282, 205, 318, 228), 80),   # 22 White Balance (AWB)
    ((52, 186, 86, 216), 60),     # 23 Focusing area (AF frame)
    ((400, 186, 451, 226), 250),  # 24 Custom Image (photo+wheel)
    ((348, 224, 374, 258), 80),   # 25 Flash Mode (lightning)
    ((392, 284, 472, 304), 30),   # 26 Operation guide (card icon+2000)
)


def test_status_icons_are_actually_drawn():
    """m59：不只测常量——#3 竖片+方框 / #21 盾形徽章顶条 / #24 照片+色轮 / #11 方框上沿 的像素实测。

    阈值来自设计原型（m59_status_icons_design.md §4）：#3 原型 156、#21 顶条 32、#24 746；旧渲染对应区域约 0。
    """
    from k3ii.ui.realscreen import render_status, BG, TEXT, STATUS_ITEMS, _font
    if not isinstance(getattr(_font(7), "path", None), str):
        import pytest
        pytest.skip("无 Windows 字体（fallback）；m70 26 项 ink 守卫未验证")
    im = render_status()
    def nonbg(box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20) if col != tuple(BG))
    assert nonbg((102, 5, 132, 27)) >= 80      # #3（原型 156；旧 0）
    assert nonbg((345, 163, 377, 168)) >= 20   # #21 徽章顶条（原型 32；旧空矩形上方 0）
    assert nonbg((400, 186, 451, 226)) >= 300  # #24（原型 746；旧 0）
    assert im.getpixel((250, 39)) == tuple(TEXT)  # #11 方框上沿（旧为 PANEL 背景）
    # m70：26 项逐项 ink（不是只靠 STATUS_LIST_ONLY 空黑名单自证）
    assert len(STATUS_INK_GUARDS) == len(STATUS_ITEMS) == 26
    def ink(box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20) if max(col) >= 60)
    weak = []
    for n, ((box, floor), name) in enumerate(zip(STATUS_INK_GUARDS, STATUS_ITEMS), 1):
        got = ink(box)
        if got < floor:
            weak.append((n, name, box, got, floor))
    assert not weak, "26 项中有区域 ink 不足: %r" % (weak,)
    assert ink((338, 160, 385, 186)) >= 80  # #21 完整徽章区（含下沿/内框；ink 实测 197）


# ---- m60：Playback 组（入口 / selection 浮层 / Histogram / stub）-----------------

PB_MODES = ("Standard Information Display", "Detailed Information Display",
            "Histogram Display", "RGB Histogram Display", "No Information Display")
PB_HIST = ("Histogram (Brightness)", "Switch RGB histogram/Brightness histogram", "Protect setting",
           "Card slot number in use", "Folder number-File number", "Save RAW Data", "File Format",
           "Shutter speed", "Aperture value", "Sensitivity", "EV Compensation",
           "Histogram (R)", "Histogram (G)", "Histogram (B)")


def test_playback_mode_and_hist_items_are_manual_text():
    """m60：5 种回放显示模式 + Histogram 14 字段原文（txt 1099–1123 / 1457–1486）。"""
    from k3ii.ui.realscreen import PB_DISPLAY_MODES, PB_HIST_ITEMS
    assert PB_DISPLAY_MODES == PB_MODES
    assert PB_HIST_ITEMS == PB_HIST
    assert len(PB_DISPLAY_MODES) == 5 and len(PB_HIST_ITEMS) == 14


def test_play_enters_playback_and_returns_to_origin(tmp_path):
    """PLAY：从 status/panel/select/liveview 任一处进入 pb_std，再按回原页；Playback 内 LIVE 忽略。"""
    from k3ii.ui.realscreen import RealStatusSource, CAPTION, CAPTION_PANEL, CAPTION_SELECT, CAPTION_LIVEVIEW, CAPTION_PB_STD
    src = RealStatusSource(tmp_path / "x.png")
    assert src.page == "status"
    assert src.handle_key("PLAY") is True and src.page == "pb_std" and src.caption == CAPTION_PB_STD
    assert src.handle_key("LIVE") is False and src.page == "pb_std", "Playback 内 LIVE 忽略，避免双栈"
    # v35.0 P2：Playback 内 MENU 也接宿主演示菜单（从 B1 起）；退出回原回放页，不改变 PLAY 语义。
    assert src.handle_key("KEY90") is True and src.page == "menu" and src._menu.tab_code == "B1"
    assert src.handle_key("KEY90") is True and src.page == "pb_std" and src.caption == CAPTION_PB_STD
    assert src.handle_key("PLAY") is True and src.page == "status" and src.caption == CAPTION
    # 从 panel 进入→回 panel；从 select 进入→回 select
    assert src.handle_key("KEY8F") is True and src.page == "panel" and src.handle_key("PLAY") is True
    assert src.handle_key("PLAY") is True and src.page == "panel" and src.caption == CAPTION_PANEL
    assert src.handle_key("KEY8F") is True and src.page == "select" and src.handle_key("PLAY") is True
    assert src.handle_key("PLAY") is True and src.page == "select" and src.caption == CAPTION_SELECT
    # 从 liveview 进入→回 liveview；非 Playback 的 DISP 三态不受影响
    assert src.handle_key("LIVE") is True and src.page == "liveview"
    assert src.handle_key("PLAY") is True and src.page == "pb_std"
    assert src.handle_key("PLAY") is True and src.page == "liveview" and src.caption == CAPTION_LIVEVIEW
    assert src.handle_key("KEY8F") is False, "liveview 页 DISP 仍不动作"
    assert src.handle_key("LIVE") is True and src.page == "select"


def test_playback_selection_overlay_navigation_and_confirm(tmp_path):
    """KEY8F 开 5 项浮层；4WL/4WR 移高亮（循环）；4WOK 确认到对应页；DISP 取消回上次确认模式。"""
    from k3ii.ui.realscreen import (RealStatusSource, PB_MODE_PAGES, CAPTION_PB_SELECT,
                                    CAPTION_PB_HIST, CAPTION_PB_DETAIL, CAPTION_PB_NONE)
    src = RealStatusSource(tmp_path / "x.png")
    assert src.handle_key("PLAY") is True and src.page == "pb_std"
    assert src.handle_key("KEY8F") is True and src.page == "pb_select" and src.caption == CAPTION_PB_SELECT
    assert src.capture()["info"]["selected"] == 0
    assert src.handle_key("4WR") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WL") is True and src.capture()["info"]["selected"] == 0
    assert src.handle_key("4WL") is True and src.capture()["info"]["selected"] == 4, "循环到末尾"
    assert src.handle_key("4WOK") is True and src.page == "pb_none" and src.caption == CAPTION_PB_NONE
    # 从 pb_none 再开浮层：高亮=4；左移 2 次 → 2（Histogram）→ 确认
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 4
    assert src.handle_key("4WL") is True and src.handle_key("4WL") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("4WOK") is True and src.page == "pb_hist" and src.caption == CAPTION_PB_HIST
    # 从 pb_hist 开浮层→右移到 3（RGB）→ 4WOK → pb_hist_rgb
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("4WR") is True and src.handle_key("4WOK") is True and src.page == "pb_hist_rgb"
    # 从 pb_hist_rgb 开浮层→右移到 0（循环）→确认→pb_std；再从 pb_std 选 1→pb_detail（m61 真页）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 3
    for _ in range(2):
        assert src.handle_key("4WR") is True
    assert src.capture()["info"]["selected"] == 0
    assert src.handle_key("4WOK") is True and src.page == "pb_std"
    assert src.handle_key("KEY8F") is True and src.handle_key("4WR") is True and src.handle_key("4WOK") is True
    assert src.page == "pb_detail" and src.caption == CAPTION_PB_DETAIL
    # DISP 取消：从 pb_detail 开浮层→右移→KEY8F → 回 pb_detail（不改模式）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WR") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("KEY8F") is True and src.page == "pb_detail"
    # 4WOK 在非浮层 no-op；PLAY 退出回原页
    assert src.handle_key("4WOK") is False and src.page == "pb_detail"
    assert src.handle_key("PLAY") is True and src.page == "status"
    assert PB_MODE_PAGES == ("pb_std", "pb_detail", "pb_hist", "pb_hist_rgb", "pb_none")


def test_playback_hist_brightness_rgb_toggle(tmp_path):
    """非浮层 4WL/4WR 在 Histogram 页切 Brightness↔RGB（手册 ▲▼ 的宿主演示）；其它页 no-op。"""
    from k3ii.ui.realscreen import RealStatusSource, CAPTION_PB_HIST
    src = RealStatusSource(tmp_path / "x.png")
    assert src.handle_key("PLAY") is True and src.handle_key("KEY8F") is True
    for _ in range(2):
        assert src.handle_key("4WR") is True
    assert src.handle_key("4WOK") is True and src.page == "pb_hist"
    assert src.capture()["info"]["hist_kind"] == "bright"
    assert src.handle_key("4WR") is True and src.page == "pb_hist_rgb" and src.caption == CAPTION_PB_HIST
    assert src.capture()["info"]["hist_kind"] == "rgb"
    assert src.handle_key("4WL") is True and src.page == "pb_hist"
    assert src.handle_key("4WL") is True and src.page == "pb_hist_rgb", "4WL/4WR 都切换（▲▼ 两键同义）"
    assert src.handle_key("4WOK") is False
    # 从 pb_hist_rgb 开浮层选 1 → Detailed（m61 真页）；非浮层 4WL/4WR = Still p1↔Page 2 翻页
    assert src.page == "pb_hist_rgb"
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 3
    assert src.handle_key("4WL") is True and src.handle_key("4WOK") is True   # 3→2 → pb_hist
    assert src.page == "pb_hist"
    assert src.handle_key("KEY8F") is True and src.handle_key("4WL") is True and src.handle_key("4WOK") is True  # 2→1
    assert src.page == "pb_detail"
    assert src.capture()["info"]["detail_part"] == 1
    assert src.handle_key("4WR") is True and src.capture()["info"]["detail_part"] == 2, "4WR → Page 2"
    assert src.handle_key("4WR") is False, "Page 2 再右移：边界 no-op"
    assert src.handle_key("4WL") is True and src.capture()["info"]["detail_part"] == 1, "4WL → 第 1 页"
    assert src.handle_key("4WL") is False, "第 1 页再左移：边界 no-op"
    assert src.handle_key("4WOK") is False


def test_playback_renders_are_480x320_and_distinct():
    """所有 Playback 渲染 480×320 RGB 确定性；selection 高亮不同 / Brightness≠RGB / Standard≠None / detail p1≠p2。"""
    from k3ii.ui.realscreen import (render_pb_standard, render_pb_none, render_pb_select, render_pb_hist,
                                    render_pb_detail, PB_DISPLAY_MODES)
    def raw(im):
        import io
        b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()
    factories = {"std": render_pb_standard, "none": render_pb_none, "sel0": lambda: render_pb_select(0),
                 "sel2": lambda: render_pb_select(2), "bright": lambda: render_pb_hist("bright"),
                 "rgb": lambda: render_pb_hist("rgb"), "detail1": lambda: render_pb_detail(1),
                 "detail2": lambda: render_pb_detail(2)}
    imgs = {name: fn() for name, fn in factories.items()}
    for name, im in imgs.items():
        assert im.size == (480, 320) and im.mode == "RGB", name
        assert raw(im) == raw(factories[name]()), "确定性：" + name
    assert raw(imgs["sel0"]) != raw(imgs["sel2"])
    assert raw(imgs["bright"]) != raw(imgs["rgb"])
    assert raw(imgs["std"]) != raw(imgs["none"])
    assert raw(imgs["std"]) != raw(imgs["detail1"])
    assert raw(imgs["detail1"]) != raw(imgs["detail2"])
    # selection 不越界（selected 取模）：5 → 0；99 → 4（No Information）
    assert raw(render_pb_select(len(PB_DISPLAY_MODES))) == raw(imgs["sel0"])
    assert raw(render_pb_select(99)) == raw(render_pb_select(4))


def test_playback_captions_sources_and_info(tmp_path):
    """每页 caption 双标（印刷/PDF）+ 宿主绘制/占位/非固件像素；info 字段如实。"""
    from k3ii.ui.realscreen import RealStatusSource, PB_DISPLAY_MODES, PB_HIST_ITEMS
    src = RealStatusSource(tmp_path / "x.png")
    def info():
        return src.capture()["info"]
    assert src.handle_key("PLAY") is True
    cap = info()
    assert cap["source"] == "manual 印刷 p.14 (PDF p.16)" and cap["playback_image_placeholder"] is True
    assert "印刷 p.14" in src.caption and "PDF p.16" in src.caption
    assert "宿主绘制" in src.caption and "占位" in src.caption and "非固件像素" in src.caption
    # selection
    assert src.handle_key("KEY8F") is True
    i = info()
    assert i["options"] == list(PB_DISPLAY_MODES) and i["select_implemented"] is True and i["selected"] == 0
    assert i["host_demo_only"] is True   # m75：明确仅宿主演示，不是固件 C/D/E 选择
    assert "selection" in src.caption and "印刷 p.14" in src.caption and "PDF p.16" in src.caption
    assert "宿主绘制" in src.caption and "非固件像素" in src.caption
    # detailed（Still p1，m61 真页）
    assert src.handle_key("4WR") is True and src.handle_key("4WOK") is True and src.page == "pb_detail"
    i = info()
    assert i["detail_implemented"] is True and i["fields_total"] == 50 and i["fields_drawn"] == 46
    assert i["detail_part"] == 1 and i["fields_on_page"] == 38 and i["detail_pages"] == 2
    assert i["detail_kind"] == "still" and i["movies_implemented"] is True and i["playback_image_placeholder"] is True
    assert "Detailed" in src.caption and "印刷 p.14–15" in src.caption and "PDF p.16–17" in src.caption
    assert "宿主绘制" in src.caption and "占位" in src.caption and "非固件像素" in src.caption
    # 4WR → Page 2（8 个新字段 + 回显）；4WL 回 p1
    assert src.handle_key("4WR") is True and info()["detail_part"] == 2 and info()["fields_on_page"] == 15
    assert src.handle_key("4WL") is True and info()["detail_part"] == 1
    # hist bright（从 detailed 开浮层高亮=1，右移到 2 → Histogram）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WR") is True and src.handle_key("4WOK") is True
    assert src.page == "pb_hist"
    i = info()
    assert i["fields"] == len(PB_HIST_ITEMS) == 14 and i["hist_kind"] == "bright"
    assert "印刷 p.15" in src.caption and "PDF p.17" in src.caption and "示意" in src.caption
    assert "占位" in src.caption and "非固件像素" in src.caption
    # hist rgb
    assert src.handle_key("4WR") is True and info()["hist_kind"] == "rgb"
    assert "RGB" in src.caption and "印刷 p.15" in src.caption
    # none（从 pb_hist_rgb 开浮层高亮=3，右移 1 到 4 → No Information）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 3
    assert src.handle_key("4WR") is True and src.capture()["info"]["selected"] == 4
    assert src.handle_key("4WOK") is True and src.page == "pb_none"
    i = info()
    assert i["playback_image_placeholder"] is True
    assert "No Information Display" in src.caption and "印刷 p.14" in src.caption and "PDF p.16" in src.caption
    assert "占位" in src.caption and "非固件像素" in src.caption


# ---- m61：Detailed Information Display · Still 46 项（p1 1–38 + Page 2 43–50）--------------------

DETAILED_GOLDEN = (
    "Captured image", "Rotation information",
    "Exposure Mode", "Digital Filter",
    "Transferred via wireless LAN", "Protect setting",
    "Card slot number in use", "Folder number-File number",
    "Drive Mode", "Flash Mode",
    "Flash Exposure Compensation", "Color Moiré Correction",
    "Shutter speed", "Aperture value",
    "Shake Reduction/Horizon Correction/Movie SR", "Sensitivity",
    "EV Compensation", "Focus Method",
    "AE Metering", "Focusing area (AF point)",
    "White Balance", "White Balance fine-tuning",
    "HDR Capture/Pixel Shift Resolution/AA Filter Simulator", "Lens focal length",
    "File Format", "JPEG Recorded Pixels/Movie Recorded Pixels",
    "JPEG Quality", "Color Space",
    "Highlight Correction", "Shadow Correction",
    "Distortion Correction", "Peripheral Illumination Correction",
    "Lateral Chromatic Aberration Adjustment", "Diffraction Correction",
    "Color Fringe Correction", "Custom Image setting",
    "Custom Image parameters", "Shooting date and time",
    "Length of time of the recorded movie", "Recording Sound Level",
    "Sound", "Framerate",
    "Altitude", "Lens direction",
    "Latitude", "Longitude",
    "Universal Coordinated Time", "Tampered image warning",
    "Photographer", "Copyright Holder",
)


def test_detailed_items_and_id_sets_cover_union_50():
    """m61：Detailed 50 字段原文 golden；Still p1 1–38 + Page2 43–50 = 46；Movies 28；三组互斥并集=1..50。"""
    from k3ii.ui.realscreen import (DETAILED_ITEMS, DETAILED_STILL_P1_IDS, DETAILED_PAGE2_IDS,
                                    DETAILED_STILL_IDS, DETAILED_MOVIE_IDS)
    assert DETAILED_ITEMS == DETAILED_GOLDEN
    assert len(DETAILED_ITEMS) == 50 and len(set(DETAILED_ITEMS)) == 50
    assert DETAILED_STILL_P1_IDS == tuple(range(1, 39)) and len(DETAILED_STILL_P1_IDS) == 38
    assert DETAILED_PAGE2_IDS == (43, 44, 45, 46, 47, 48, 49, 50)
    assert DETAILED_STILL_IDS == DETAILED_STILL_P1_IDS + DETAILED_PAGE2_IDS and len(DETAILED_STILL_IDS) == 46
    assert DETAILED_MOVIE_IDS == (1, 3, 4, 5, 6, 7, 8, 9, 13, 14, 15, 16, 17, 19, 21, 22,
                                  24, 25, 26, 29, 35, 36, 37, 38, 39, 40, 41, 42)
    s1, s2, mv = set(DETAILED_STILL_P1_IDS), set(DETAILED_PAGE2_IDS), set(DETAILED_MOVIE_IDS)
    assert len(s1) == 38 and len(s2) == 8 and len(mv) == 28
    assert s1.isdisjoint(s2) and s2.isdisjoint(mv), "Still p1 与 Page2 互斥；Page2 的 43–50 不在 Movies"
    assert s1 & mv == mv - {39, 40, 41, 42}, "Movies 与 Still p1 共享 24 项，另多 39–42"
    assert mv - s1 == {39, 40, 41, 42}, "39–42 只在 Movies"
    assert s1 | s2 | mv == set(range(1, 51)), "50 字段并集 = 1..50（不是一屏 50 项）"
    for i in (2, 10, 11, 12, 18, 20, 23, 27, 28, 30, 31, 32, 33, 34):
        assert i in s1 and i not in mv, i
    assert DETAILED_GOLDEN[38] == "Length of time of the recorded movie"
    assert DETAILED_GOLDEN[49] == "Copyright Holder"


def test_detailed_render_pages_size_and_pixels():
    """m61：render_pb_detail(1/2) 480×320 RGB 且不同；关键区块确有非背景像素；非法 part 报错。"""
    import pytest
    from k3ii.ui.realscreen import render_pb_detail, BG
    p1, p2 = render_pb_detail(1), render_pb_detail(2)
    for im in (p1, p2):
        assert im.size == (480, 320) and im.mode == "RGB"
    assert p1.tobytes() != p2.tobytes()
    with pytest.raises(ValueError):
        render_pb_detail(0)
    with pytest.raises(ValueError):
        render_pb_detail(3)
    fill1, fill2 = (17, 19, 22), (20, 20, 20)
    def nonbg(im, box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20)
                   if col not in (tuple(BG), fill1, fill2))
    assert nonbg(p1, (6, 6, 112, 88)) >= 800            # #1 缩略图占位+#2 角标
    assert nonbg(p1, (268, 96, 378, 158)) >= 200        # #20 AF 暗框+内点
    assert nonbg(p1, (384, 62, 476, 306)) >= 500        # 右栏 #37 7 行图标+±0
    assert nonbg(p1, (168, 212, 378, 236)) >= 400       # #29–35 七图标
    assert nonbg(p1, (8, 262, 320, 292)) >= 500         # #28/#38 底行
    assert nonbg(p2, (214, 36, 470, 96)) >= 250         # #43–46 高度/方向/经纬度
    assert nonbg(p2, (8, 138, 320, 182)) >= 400         # #49 + #48 串
    assert nonbg(p2, (8, 196, 320, 244)) >= 400         # #50 + #48 第二次警告


def test_detailed_state_paging_reset_and_info(tmp_path):
    """m61：Detailed 真页进出/翻页/重置：每次确认进入从 p1 起；4WR p2 / 4WL p1 边界 no-op；取消保留 part。"""
    from k3ii.ui.realscreen import RealStatusSource, CAPTION_PB_DETAIL
    src = RealStatusSource(tmp_path / "x.png")
    def info():
        return src.capture()["info"]
    assert src.handle_key("PLAY") is True
    assert src.handle_key("KEY8F") is True and src.handle_key("4WR") is True and src.handle_key("4WOK") is True
    assert src.page == "pb_detail" and src.caption == CAPTION_PB_DETAIL
    i = info()
    assert i["detail_implemented"] is True and i["detail_pages"] == 2 and i["detail_part"] == 1
    assert i["fields_on_page"] == 38 and i["fields_drawn"] == 46 and i["fields_total"] == 50
    assert i["detail_kind"] == "still" and i["movies_implemented"] is True and i["playback_image_placeholder"] is True
    assert src.handle_key("4WR") is True and info()["detail_part"] == 2 and info()["fields_on_page"] == 15
    # 退出再进：part 重置 1
    assert src.handle_key("PLAY") is True and src.page == "status"
    assert src.handle_key("PLAY") is True and src.page == "pb_std"
    assert src.handle_key("KEY8F") is True and src.handle_key("4WR") is True and src.handle_key("4WOK") is True
    assert info()["detail_part"] == 1
    # 到 p2 → 浮层选 Histogram → 再回 Detailed（确认 1）：从 p1 起
    assert src.handle_key("4WR") is True and info()["detail_part"] == 2
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WR") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("4WOK") is True and src.page == "pb_hist"
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("4WL") is True and src.handle_key("4WOK") is True and src.page == "pb_detail"
    assert info()["detail_part"] == 1
    # 取消浮层不改 part：p2 → 开浮层 → 左移 → KEY8F 取消 → 仍 pb_detail part2
    assert src.handle_key("4WR") is True and info()["detail_part"] == 2
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WL") is True and src.capture()["info"]["selected"] == 0
    assert src.handle_key("KEY8F") is True and src.page == "pb_detail" and info()["detail_part"] == 2
    assert src.caption == CAPTION_PB_DETAIL


# ---- m62：Detailed Movies 28 项（含 39–42）+ KEY91 Still/Movies 宿主示例切换；并集 50 闭环 ------------------

def test_detailed_movie_example_and_render():
    """m62：Movies 示例值/编号 28；render_pb_detail_movie 480×320 确定性、≠Still 两页、关键区块 non-BG。"""
    from k3ii.ui.realscreen import (DETAILED_MOVIE_EXAMPLE, DETAILED_MOVIE_IDS, render_pb_detail_movie,
                                    render_pb_detail, BG)
    ex = DETAILED_MOVIE_EXAMPLE
    assert ex["duration"] == "10'10\"" and ex["shutter"] == "1/125" and ex["aperture"] == "F8.0"
    assert ex["iso"] == "1600" and ex["ev"] == "0.0" and ex["wb"] == "5000K" and ex["wb_fine"] == "G1A1"
    assert ex["focal"] == "55.0mm" and ex["format"] == "Movie" and ex["pixels"] == "FHD"
    assert ex["framerate"] == "30p" and ex["audio_auto"] == "AUTO"
    assert ex["sound_l"] == "L" and ex["sound_r"] == "R"
    assert ex["date"] == "05/05/2015" and ex["time"] == "10:30 AM" and ex["file"] == "100-0001"
    assert len(DETAILED_MOVIE_IDS) == 28 and {39, 40, 41, 42} <= set(DETAILED_MOVIE_IDS)
    mv = render_pb_detail_movie()
    assert mv.size == (480, 320) and mv.mode == "RGB"
    assert mv.tobytes() == render_pb_detail_movie().tobytes(), "确定性"
    assert mv.tobytes() != render_pb_detail(1).tobytes() and mv.tobytes() != render_pb_detail(2).tobytes()
    def nonbg(im, box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20)
                   if col not in (tuple(BG), (17, 19, 22), (20, 20, 20)))
    assert nonbg(mv, (6, 6, 112, 88)) >= 800       # #1 thumbnail
    assert nonbg(mv, (250, 44, 380, 74)) >= 80     # #39 10'10"
    assert nonbg(mv, (200, 96, 360, 124)) >= 150   # #40 mic/AUTO + #41 L/R
    assert nonbg(mv, (8, 212, 270, 236)) >= 400    # #25 Movie / #26 FHD / #42 30p / #29,#35 AUTO
    assert nonbg(mv, (60, 262, 300, 290)) >= 400   # #38 date/time
    assert nonbg(mv, (384, 62, 476, 306)) >= 500   # right column #37 7×±0


def test_detailed_movie_toggle_caption_and_info(tmp_path):
    """m62：KEY91 仅在 Detailed 页切 Still↔Movies（宿主示例）；info 随变；退出/进入/重新确认回 Still。"""
    from k3ii.ui.realscreen import (RealStatusSource, CAPTION_PB_DETAIL, CAPTION_PB_DETAIL_MOVIE,
                                    CAPTION_PB_HIST, PB_DISPLAY_MODES)
    src = RealStatusSource(tmp_path / "x.png")
    def info():
        return src.capture()["info"]
    assert src.handle_key("PLAY") is True
    assert src.handle_key("KEY8F") is True and src.handle_key("4WR") is True and src.handle_key("4WOK") is True
    assert src.page == "pb_detail" and src.caption == CAPTION_PB_DETAIL
    i = info()
    assert i["detail_kind"] == "still" and i["detail_pages"] == 2 and i["fields_drawn"] == 46
    # KEY91：切 Movies 示例（page 仍 pb_detail；caption 变；28 项；单页不翻）
    assert src.handle_key("KEY91") is True and src.page == "pb_detail"
    assert src.caption == CAPTION_PB_DETAIL_MOVIE and src.caption != CAPTION_PB_DETAIL
    i = info()
    assert i["detail_kind"] == "movie" and i["detail_part"] == 1 and i["detail_pages"] == 1
    assert i["fields_drawn"] == 28 and i["fields_on_page"] == 28 and i["fields_total"] == 50
    assert i["movies_implemented"] is True and i["playback_image_placeholder"] is True
    assert "Movies" in src.caption and "印刷 p.14–15" in src.caption and "PDF p.16–17" in src.caption
    assert "宿主绘制" in src.caption and "占位" in src.caption and "非固件像素" in src.caption
    assert src.handle_key("4WR") is False and src.handle_key("4WL") is False, "Movies 单页不翻"
    assert src.handle_key("4WOK") is False
    # KEY91 回 Still p1；4WR → p2；再切 Movies 回 Still 时 part 重置 1
    assert src.handle_key("KEY91") is True and src.caption == CAPTION_PB_DETAIL and info()["detail_kind"] == "still"
    assert info()["fields_drawn"] == 46 and info()["fields_on_page"] == 38
    assert src.handle_key("4WR") is True and info()["detail_part"] == 2 and info()["fields_on_page"] == 15
    assert src.handle_key("KEY91") is True and info()["detail_kind"] == "movie" and info()["detail_part"] == 1
    assert src.handle_key("KEY91") is True and info()["detail_kind"] == "still"
    assert info()["detail_part"] == 1 and info()["fields_on_page"] == 38, "切回 Still 从 p1 起"
    # 非 Detailed 页 KEY91 不动作（std / hist）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WR") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("4WOK") is True and src.page == "pb_hist" and src.caption == CAPTION_PB_HIST
    assert src.handle_key("KEY91") is False and src.page == "pb_hist"
    # 再次经浮层确认 1 → 总是 Still p1（即使上次是 Movies）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("4WL") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WOK") is True and src.page == "pb_detail"
    assert src.caption == CAPTION_PB_DETAIL and info()["detail_kind"] == "still" and info()["detail_part"] == 1
    # 退出再进 → Still
    assert src.handle_key("KEY91") is True and info()["detail_kind"] == "movie"
    assert src.handle_key("PLAY") is True and src.page == "status"
    assert src.handle_key("PLAY") is True and src.page == "pb_std"
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 0
    assert src.handle_key("4WR") is True and src.handle_key("4WOK") is True and src.page == "pb_detail"
    assert info()["detail_kind"] == "still" and src.caption == CAPTION_PB_DETAIL
    assert PB_DISPLAY_MODES[1] == "Detailed Information Display"


def test_detailed_movie_overlay_cancel_restores_movie_caption(tmp_path):
    """m65/M1：Movies Detailed → 浮层 → DISP 取消，caption 必须回 Movies（不是 Still）；离开后 kind 清回 still。"""
    from k3ii.ui.realscreen import (RealStatusSource, CAPTION_PB_DETAIL, CAPTION_PB_DETAIL_MOVIE)
    src = RealStatusSource(tmp_path / "x.png")
    for k in ("PLAY", "KEY8F", "4WR", "4WOK", "KEY91", "KEY8F", "KEY8F"):
        assert src.handle_key(k) is True, k
    assert src.page == "pb_detail" and src._pb_detail_kind == "movie"
    i = src.capture()["info"]
    assert i["detail_kind"] == "movie" and i["fields_drawn"] == 28 and i["fields_on_page"] == 28
    assert src.caption == CAPTION_PB_DETAIL_MOVIE and src.caption != CAPTION_PB_DETAIL
    # 离开 Playback 后 kind 清回 still（便于重进从 Still 开始）
    assert src.handle_key("PLAY") is True and src.page == "status"
    assert src._pb_detail_kind == "still"
    assert src.handle_key("PLAY") is True and src.page == "pb_std"
    assert src._pb_detail_kind == "still"


def test_playback_caption_matches_state_for_all_reachable_states(tmp_path):
    """m65/M1 + m76 回归网：枚举 13 键下所有可达状态，caption 必须与 (page, detail_kind, panel_variant) 一致（修复前 60 个 movie 状态错）。"""
    from collections import deque
    from k3ii.ui.realscreen import (RealStatusSource, CAPTION_PB_DETAIL, CAPTION_PB_DETAIL_MOVIE, PANEL_CAPTIONS)
    from k3ii.ui.keylabels import REALSCREEN_KEY_ORDER
    from k3ii.ui.hostmenu import HostMenuModel
    attrs = ("page", "caption", "_before_live", "_before_playback", "_before_menu", "_pb_mode",
             "_pb_sel", "_pb_detail_part", "_pb_detail_kind", "panel_variant")
    n = len(attrs)   # menu layer/index 紧随其后（仅 menu 页有意义；其它页折叠为 None 防状态爆炸）

    def make(state):
        s = RealStatusSource(tmp_path / "x.png")
        for a, v in zip(attrs, state[:n]):
            setattr(s, a, v)
        if state[n] is not None:
            layer, tab, ri, si, did, di = state[n:n + 6]
            m = HostMenuModel(tab=tab)
            m.layer = layer
            m.root_index = ri
            m.sub_index = si
            m.detail_item_id = did
            m.detail_index = di
            s._menu = m
        return s

    def state_of(s):
        base = tuple(getattr(s, a) for a in attrs)
        if s.page == "menu":
            m = s._menu
            return base + (m.layer, m.tab_code, m.root_index, m.sub_index, m.detail_item_id, m.detail_index)
        return base + (None,) * 6

    start = state_of(RealStatusSource(tmp_path / "x.png"))
    seen = {start}
    todo = deque([start])
    while todo:
        st = todo.popleft()
        for k in REALSCREEN_KEY_ORDER:
            # v35 P2：菜单有 14 页签×目录行的内部状态；若从每个可达来源态展开完整菜单，
            # 状态数是 来源态数 × 菜单内部态数的乘积（实测 8s 已 19.6 万）。这里 BFS 只枚举
            # 非菜单态；随后按 (page, panel_variant, pb_detail_kind) 等价类覆盖全部来源类型，
            # 逐类验证 MENU 入口（非 Playback→A1 / Playback→B1）与退出恢复。
            if k == "KEY90":
                continue
            nxt = make(st)
            nxt.handle_key(k)
            s2 = state_of(nxt)
            if s2 not in seen:
                seen.add(s2)
                todo.append(s2)
    bad = []
    for st in seen:
        page = st[0]
        if page == "menu":
            bad.append(st)   # BFS 不应出现菜单内部态
            continue
        if page == "pb_detail":
            want = CAPTION_PB_DETAIL_MOVIE if st[8] == "movie" else CAPTION_PB_DETAIL
        elif page == "panel":
            want = PANEL_CAPTIONS[st[9]]
        else:
            want = RealStatusSource.CAPTIONS[page]
        if st[1] != want:
            bad.append(st)
    assert not bad, "caption 与状态不一致（%d 个）: %r" % (len(bad), bad[:3])
    assert len(seen) >= 3000, "可达状态异常少: %d" % len(seen)
    # v35 P2：枚举全部来源等价类（应覆盖 status/panel A·LV·C/select/liveview/全部 pb_*，
    # 含 pb_detail Still 与 Movies），每类取一个真实可达态验证进入/退出菜单。
    classes = {}
    for st in seen:
        key = (st[0], st[9] if st[0] == "panel" else None, st[8] if st[0] == "pb_detail" else None)
        classes.setdefault(key, st)
    expected = {("status", None, None), ("panel", "A", None), ("panel", "LV", None), ("panel", "C", None),
                ("select", None, None), ("liveview", None, None), ("pb_std", None, None),
                ("pb_select", None, None), ("pb_detail", None, "still"), ("pb_detail", None, "movie"),
                ("pb_hist", None, None), ("pb_hist_rgb", None, None), ("pb_none", None, None)}
    assert expected <= set(classes), set(classes)
    for key in sorted(classes, key=str):
        st = classes[key]
        s = make(st)
        orig = (s.page, s.caption, s._pb_mode, s._pb_sel, s._pb_detail_part, s._pb_detail_kind, s._before_playback)
        assert s.handle_key("KEY90") is True and s.page == "menu", key
        assert s.caption == RealStatusSource.CAPTIONS["menu"]
        want_tab = "B1" if st[0].startswith("pb_") else "A1"
        assert s._menu.tab_code == want_tab and s._menu.layer == "root" and s._menu.root_index == 0, key
        assert s.handle_key("KEY90") is True
        assert s.page == orig[0] and s.caption == orig[1], key
        assert (s._pb_mode, s._pb_sel, s._pb_detail_part, s._pb_detail_kind, s._before_playback) == orig[2:], key
