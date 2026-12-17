# -*- coding: utf-8 -*-
"""真机显示（路线 A：按官方手册字段/版式复刻的 K-3 II 屏幕）单测。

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
    assert cap["info"]["select_implemented"] is False
    assert "印刷 p.13" in cap["info"]["source"] and "PDF p.15" in cap["info"]["source"]
    assert src.handle_key("KEY8F") is True          # DISP：select → status
    assert src.page == "status" and src.caption == CAPTION
    # 别的键不改页（m49：不拿四向/4WOK/MENU 假做选择）
    for k in ("AF", "S1", "S2", "KEY90", "KEY91", "4WU", "4WD", "4WL", "4WR", "4WOK"):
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
    assert "字段" in R.CAPTION_PANEL and "非手册版面" in R.CAPTION_PANEL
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
    for k in ("AF", "S1", "S2", "KEY90", "KEY91", "4WU", "4WOK"):
        assert src.handle_key(k) is False and src.page == "liveview"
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
    assert "Playback" in text and "PLAY" in text
    from k3ii.ui import keylabels as KL
    # m60：11 键 2 行 = 6 直读 + LIVE + PLAY + 4WL/4WR/4WOK
    assert KL.REALSCREEN_KEY_ORDER == KL.KEY_ORDER + ("LIVE", "PLAY", "4WL", "4WR", "4WOK")
    assert len(KL.REALSCREEN_KEY_ORDER) == 11
    assert "PLAY" not in KL.MATRIX_LABELS and "PLAY" not in KL.KEY_LABELS, "PLAY 是宿主演示键，不是固件键名"
    for n in ("4WL", "4WR", "4WOK"):
        assert n in KL.MATRIX_LABELS, n
    from k3ii.ui.layout import grid_rects
    rects = grid_rects(11, (0, 0, 640, 132), columns=6, gap=6, pad=6)
    assert len(rects) == 11
    assert rects[0][1] == rects[5][1] and rects[6][1] == rects[10][1] and rects[0][1] != rects[6][1]
    assert all(x + w <= 640 and y + h <= 132 for (x, y, w, h) in rects)


def test_wrap_label_keeps_full_manual_names_within_cell():
    """m52/m56：Control Panel 索引格不截短 —— 28 项原文折成 ≤3 行 × ≤23 字符、不丢字、像素宽 ≤100px。"""
    from PIL import Image, ImageDraw
    from k3ii.ui.realscreen import PANEL_ITEMS, W, H, _font, render_panel, wrap_label
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    f7 = _font(7)
    for name in PANEL_ITEMS:
        lines = wrap_label(name, 23)
        assert 1 <= len(lines) <= 3, (name, lines)
        assert all(len(ln) <= 23 for ln in lines), (name, lines)
        assert "".join(lines).replace(" ", "") == name.replace(" ", ""), (name, lines)
        # m56：在当前字体下像素宽必须放进格内可用宽度（x+13 → 格右缘 114，留余量 → ≤100px）
        assert max(d.textlength(ln, font=f7) for ln in lines) <= 100, (name, lines)
    # 最长的两项确实需要折行（不是靠截断）
    assert len(wrap_label("JPEG Recorded Pixels and Quality Level/Movie Recorded Pixels", 23)) >= 2
    assert len(wrap_label("Number of recordable still pictures/Movie recordable time", 23)) >= 2
    # 画面确实能渲染（不是只测纯函数）
    assert render_panel().size == (W, H) == (480, 320)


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


def test_status_icons_are_actually_drawn():
    """m59：不只测常量——#3 竖片+方框 / #21 盾形徽章顶条 / #24 照片+色轮 / #11 方框上沿 的像素实测。

    阈值来自设计原型（m59_status_icons_design.md §4）：#3 原型 156、#21 顶条 32、#24 746；旧渲染对应区域约 0。
    """
    from k3ii.ui.realscreen import render_status, BG, TEXT
    im = render_status()
    def nonbg(box):
        return sum(c for c, col in im.crop(box).getcolors(1 << 20) if col != tuple(BG))
    assert nonbg((102, 5, 132, 27)) >= 80      # #3（原型 156；旧 0）
    assert nonbg((345, 163, 377, 168)) >= 20   # #21 徽章顶条（原型 32；旧空矩形上方 0）
    assert nonbg((400, 186, 451, 226)) >= 300  # #24（原型 746；旧 0）
    assert im.getpixel((250, 39)) == tuple(TEXT)  # #11 方框上沿（旧为 PANEL 背景）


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
    assert src.handle_key("KEY90") is False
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
                                    CAPTION_PB_HIST, CAPTION_PB_DETAIL_STUB, CAPTION_PB_NONE)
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
    # 从 pb_hist_rgb 开浮层→右移到 0（循环）→确认→pb_std；再从 pb_std 选 1→pb_detail_stub
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 3
    for _ in range(2):
        assert src.handle_key("4WR") is True
    assert src.capture()["info"]["selected"] == 0
    assert src.handle_key("4WOK") is True and src.page == "pb_std"
    assert src.handle_key("KEY8F") is True and src.handle_key("4WR") is True and src.handle_key("4WOK") is True
    assert src.page == "pb_detail_stub" and src.caption == CAPTION_PB_DETAIL_STUB
    # DISP 取消：从 pb_detail_stub 开浮层→右移→KEY8F → 回 pb_detail_stub（不改模式）
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 1
    assert src.handle_key("4WR") is True and src.capture()["info"]["selected"] == 2
    assert src.handle_key("KEY8F") is True and src.page == "pb_detail_stub"
    # 4WOK 在非浮层 no-op；PLAY 退出回原页
    assert src.handle_key("4WOK") is False and src.page == "pb_detail_stub"
    assert src.handle_key("PLAY") is True and src.page == "status"
    assert PB_MODE_PAGES == ("pb_std", "pb_detail_stub", "pb_hist", "pb_hist_rgb", "pb_none")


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
    # 非 Histogram 页的 4WL/4WR 不动作（stub 的翻页留 m61）
    assert src.page == "pb_hist_rgb"
    assert src.handle_key("KEY8F") is True and src.capture()["info"]["selected"] == 3
    assert src.handle_key("4WL") is True and src.handle_key("4WOK") is True   # 3→2 → pb_hist
    assert src.page == "pb_hist"
    assert src.handle_key("KEY8F") is True and src.handle_key("4WL") is True and src.handle_key("4WOK") is True  # 2→1
    assert src.page == "pb_detail_stub"
    assert src.handle_key("4WL") is False and src.handle_key("4WR") is False


def test_playback_renders_are_480x320_and_distinct():
    """所有 Playback 渲染 480×320 RGB 确定性；selection 高亮不同 / Brightness≠RGB / Standard≠None / stub。"""
    from k3ii.ui.realscreen import (render_pb_standard, render_pb_none, render_pb_select, render_pb_hist,
                                    render_pb_detail_stub, PB_DISPLAY_MODES)
    def raw(im):
        import io
        b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()
    imgs = {"std": render_pb_standard(), "none": render_pb_none(), "sel0": render_pb_select(0),
            "sel2": render_pb_select(2), "bright": render_pb_hist("bright"), "rgb": render_pb_hist("rgb"),
            "stub": render_pb_detail_stub()}
    for name, im in imgs.items():
        assert im.size == (480, 320) and im.mode == "RGB", name
        assert raw(im) == raw({"std": render_pb_standard, "none": render_pb_none,
                               "sel0": lambda: render_pb_select(0), "sel2": lambda: render_pb_select(2),
                               "bright": lambda: render_pb_hist("bright"), "rgb": lambda: render_pb_hist("rgb"),
                               "stub": render_pb_detail_stub}[name]()), name
    assert raw(imgs["sel0"]) != raw(imgs["sel2"])
    assert raw(imgs["bright"]) != raw(imgs["rgb"])
    assert raw(imgs["std"]) != raw(imgs["none"])
    assert raw(imgs["std"]) != raw(imgs["stub"])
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
    assert "selection" in src.caption and "印刷 p.14" in src.caption and "PDF p.16" in src.caption
    assert "宿主绘制" in src.caption and "非固件像素" in src.caption
    # stub
    assert src.handle_key("4WR") is True and src.handle_key("4WOK") is True and src.page == "pb_detail_stub"
    i = info()
    assert i["detail_implemented"] is False and i["fields_total"] == 50 and i["playback_image_placeholder"] is True
    assert "印刷 p.14–15" in src.caption and "PDF p.16–17" in src.caption and "stub" in src.caption
    # hist bright（从 stub 开浮层高亮=1，右移到 2 → Histogram）
    assert src.handle_key("KEY8F") is True and src.handle_key("4WR") is True and src.handle_key("4WOK") is True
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
