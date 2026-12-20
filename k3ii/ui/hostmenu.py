# -*- coding: utf-8 -*-
"""v35.0（Phase B / Menu P2）：宿主演示菜单纯状态模型 + 手册菜单表只读目录。

诚实边界（与 m47_routea_manual_next.md §2.4 / m102 / fwmenu 同口径）：
  * 版式意象来自官方手册 印刷 p.19（PDF p.21）「Using the Menus」顶部菜单画面；
  * **目录条目**来自手册「Menu List」印刷 p.20–26（PDF p.22–28，txt 1889–2616）的顶层条目
    与可直接转录的组内子项；文本是表格摘录（非截图 OCR）；
  * 层级/默认值对照 PDF 渲染页复核（m106）：A1–A4/B1/C1/D1–D4/E1–E4 的 91 个顶层行与 60 个组内行
    （含 E-Dial Programming 的 12 个曝光模式行 + Rotation Direction、D1 LCD Display、A3 Live View 的
    Composition Adjust.）均按手册表结构；图标型默认值/长句说明以 ASCII 摘要或 "-" 表示；
    `Language/W` 是印刷 `Language/言語` 的 ASCII 占位；Custom Setting 页签文本层为 E1–E4（渲染字形
    似 C1–C4 的字体异常，保留既有 E1–E4 口径）；不是全文复刻/非实时相机设置，不冒充真机菜单树、不写固件；
  * 页面像素由宿主 PIL 画（realscreen.render_menu），值来自 HostParams 或表格默认/示例；
  * 只有 Image Capture Settings 的 File Format / JPEG Recorded Pixels / JPEG Quality 接 HostParams；
    RAW File Format 仅 PEF 示例；其余条目只读浏览，不改任何设置。
"""

ROOT_LAYER = "root"
SUBMENU_LAYER = "image_capture"
DETAIL_LAYER = "detail"
LAYERS = (ROOT_LAYER, SUBMENU_LAYER, DETAIL_LAYER)

# 手册 PDF p.21（印刷 p.19）顶部截图的 6 个示例行；P2 保持既有 3 个 HostParams 映射。
SUBMENU_ITEMS = (
    {"id": "format", "label": "File Format", "host_key": "format"},
    {"id": "jpeg_pixels", "label": "JPEG Recorded Pixels", "host_key": "jpeg_pixels"},
    {"id": "jpeg_quality", "label": "JPEG Quality", "host_key": "jpeg_quality"},
    {"id": "raw_format", "label": "RAW File Format", "value": "PEF"},
)

# 页签目录构造辅助：item(id, label, default=..., children=...)；所有字符串必须 ASCII（PIL Arial）。
def _i(iid, label, default=None, children=None, **kw):
    d = {"id": iid, "label": label}
    if default is not None:
        d["default"] = default
    if children is not None:
        d["children"] = tuple(children)
    d.update(kw)
    return d


def _c(iid, label, default="-"):
    return {"id": iid, "label": label, "default": default}


# 手册印刷 p.20（PDF p.22）Rec. Mode A1；Exposure Mode *1 仅部分曝光模式出现（P2 目录始终列出）。
A1_ITEMS = (
    _i("exposure_mode", "Exposure Mode", "P", value="P", conditional=True),
    _i("card", "Memory Card Options", "Sequential Use", value="1"),
    _i("capture", "Image Capture Settings", "RAW 24M", children=SUBMENU_ITEMS, submenu=SUBMENU_LAYER),
    _i("af_assist", "AF Assist Light", "ON", value="ON"),
    _i("digital_filter", "Digital Filter", "OFF", value="OFF"),
    _i("hdr", "HDR Capture", "Off", value="OFF", children=(
        _c("hdr_capture", "HDR Capture", "Off"),
        _c("exposure_bracket_value", "Exposure Bracket Value", "+/-2EV"),
        _c("auto_align", "Auto Align", "On"),
    )),
    _i("pixel_shift", "Pixel Shift Resolution", "OFF", value="OFF"),
)

# 印刷 p.20–21（PDF p.22–23）A2（Lens Correction / D-Range Settings / GPS 组内含只读子项）。
A2_ITEMS = (
    _i("lens_correction", "Lens Correction", children=(
        _c("distortion_correction", "Distortion Correction", "Off"),
        _c("peripheral_illumin", "Peripheral Illumin. Corr.", "Off"),
        _c("lat_chromatic_ab_adj", "Lat-Chromatic-Ab Adj", "On"),
        _c("diffraction_correction", "Diffraction Correction", "On"),
    )),
    _i("drange_settings", "D-Range Settings", children=(
        _c("highlight_correction", "Highlight Correction", "Auto"),
        _c("shadow_correction", "Shadow Correction", "Auto"),
    )),
    _i("iso_auto_setting", "ISO AUTO Setting", "ISO 100 to ISO 3200/Standard"),
    _i("high_iso_nr", "High-ISO NR", "Auto"),
    _i("slow_shutter_speed_nr", "Slow Shutter Speed NR", "Auto"),
    _i("program_line", "Program Line", "Normal"),
    _i("gps", "GPS", children=(
        _c("gps_logging", "GPS Logging", "15sec./1hr./SD1"),
        _c("astrotracer", "ASTROTRACER", "Off"),
        _c("gps_calibration", "Calibration", "-"),
        _c("gps_additional_settings", "Additional Settings", "On/On"),
    )),
)

# 印刷 p.21（PDF p.23）A3：Live View 组含 6 个只读子项（Composition Adjust. 是组内第 6 项，
# 不是顶层行——m106 对照 PDF 渲染页纠正）；Electronic Level 2 子项。
A3_ITEMS = (
    _i("live_view", "Live View", children=(
        _c("contrast_af", "Contrast AF", "Face Detection"),
        _c("focus_peaking", "Focus Peaking", "Off"),
        _c("grid_display", "Grid Display", "Off"),
        _c("lv_histogram_display", "Histogram Display", "Off"),
        _c("lv_highlight_alert", "Highlight Alert", "Off"),
        _c("composition_adjust", "Composition Adjust.", "Off"),
    )),
    _i("electronic_level", "Electronic Level", children=(
        _c("level_viewfinder", "Viewfinder", "Off"),
        _c("level_liveview", "Live View", "On"),
    )),
    _i("horizon_correction", "Horizon Correction", "Off"),
    _i("aa_filter_simulator", "AA Filter Simulator", "Off"),
    _i("shake_reduction", "Shake Reduction", "On"),
    _i("input_focal_length", "Input Focal Length", "35mm"),
)

# 印刷 p.22–23（PDF p.24–25）A4：6 个顶层行；E-Dial Programming 是顶层第 3 项，其下 12 个曝光模式行
# + Rotation Direction，共 13 个只读子项（m106 按 PDF 渲染页纠正；模式行/默认值的文本层乱码已修正）。
# 四个电影摄影机图标行只按印刷写作 [movie-camera icon] P/Av/TAv/M，不擅自补官方模式名。
A4_ITEMS = (
    _i("instant_review", "Instant Review", children=(
        _c("display_time", "Display Time", "1sec."),
        _c("zoom_review_ir", "Zoom Review", "On"),
        _c("save_raw_data", "Save RAW Data", "On"),
        _c("delete_ir", "Delete", "On"),
        _c("ir_histogram_display", "Histogram Display", "Off"),
        _c("ir_highlight_alert", "Highlight Alert", "Off"),
    )),
    _i("digital_preview", "Digital Preview", children=(
        _c("zoom_review_dp", "Zoom Review", "On"),
        _c("save_preview_image", "Save Preview Image", "On"),
        _c("dp_histogram_display", "Histogram Display", "Off"),
        _c("dp_highlight_alert", "Highlight Alert", "Off"),
    )),
    _i("edial_programming", "E-Dial Programming", children=(
        _c("edial_p", "P", "Tv, Av, ->P"),
        _c("edial_sv", "Sv", "-, ISO, -"),
        _c("edial_tv", "Tv", "Tv, -, -"),
        _c("edial_av", "Av", "-, Av, -"),
        _c("edial_tav", "TAv", "Tv, Av, P LINE"),
        _c("edial_m", "M", "Tv, Av, P LINE"),
        _c("edial_b", "B", "-, Av, -"),
        _c("edial_x", "X", "-, Av, -"),
        _c("edial_movie_p", "[movie-camera icon] P", "-, -, -"),
        _c("edial_movie_av", "[movie-camera icon] Av", "-, Av, P LINE"),
        _c("edial_movie_tav", "[movie-camera icon] TAv", "Tv, Av, P LINE"),
        _c("edial_movie_m", "[movie-camera icon] M", "Tv, Av, P LINE"),
        _c("rotation_direction", "Rotation Direction", "Rotate Right"),
    )),
    _i("button_customization", "Button Customization", children=(
        _c("raw_fx_button", "RAW/Fx Button", "One Push File Format"),
        _c("af_button", "AF Button", "Enable AF1"),
        _c("preview_dial", "Preview Dial", "Optical Preview"),
    )),
    _i("memory", "Memory", "-"),
    _i("save_user_mode", "Save USER Mode", "-"),
)

# 印刷 p.23–24（PDF p.25–26）B1 Playback；手册此表无 B2 页签（m106 核对）。
B1_ITEMS = (
    _i("slideshow", "Slideshow", children=(
        _c("display_duration", "Display Duration", "3sec."),
        _c("screen_effect", "Screen Effect", "Off"),
        _c("repeat_playback", "Repeat Playback", "Off"),
        _c("auto_movie_playback", "Auto Movie Playback", "On"),
    )),
    _i("quick_zoom", "Quick Zoom", "Off"),
    _i("pb_highlight_alert", "Highlight Alert", "Off"),
    _i("auto_image_rotation", "Auto Image Rotation", "On"),
    _i("protect_all_images", "Protect All Images", "-"),
    _i("delete_all_images", "Delete All Images", "-"),
)

# 印刷 p.23（PDF p.25）C1 Movie；Movie Capture Settings 的图标型默认 [FullHD]/30p 按 m106 用 ASCII 摘要。
C1_ITEMS = (
    _i("movie_exposure_setting", "Exposure Setting", "Program AE"),
    _i("movie_card", "Memory Card Options", "SD1"),
    _i("movie_capture_settings", "Movie Capture Settings", "[FullHD]/30p"),
    _i("recording_sound_level", "Recording Sound Level", "Auto"),
    _i("movie_digital_filter", "Digital Filter", "No Filter"),
    _i("movie_hdr", "HDR Capture", "Off"),
    _i("movie_sr", "Movie SR", "On"),
)

# 印刷 p.24（PDF p.26）D1 Set-up 1：7 个顶层行（含 LCD Display 组 3 子项 + LCD Display Settings）。
# Language/W 是印刷 Language/言語 的 ASCII 占位（PIL Arial 无 CJK 字形）。
D1_ITEMS = (
    _i("language_w", "Language/W", "English"),
    _i("date_adjustment", "Date Adjustment", "01/01/2015"),
    _i("world_time", "World Time", "Hometown"),
    _i("text_size", "Text Size", "Standard"),
    _i("sound_effects", "Sound Effects", "Volume 3/All On"),
    _i("lcd_display", "LCD Display", children=(
        _c("guide_display", "Guide Display", "On"),
        _c("auto_screen_rotation", "Auto Screen Rotation", "On"),
        _c("display_color", "Display Color", "1"),
    )),
    _i("lcd_display_settings", "LCD Display Settings", "0"),
)

# 印刷 p.24–25（PDF p.26–27）D2 Set-up 2（File No. 组含只读子项）。
D2_ITEMS = (
    _i("usb_connection", "USB Connection", "MSC"),
    _i("hdmi_out", "HDMI Out", "Auto"),
    _i("folder_name", "Folder Name", "Date"),
    _i("create_new_folder", "Create New Folder", "-"),
    _i("file_name", "File Name", "IMGP/_IMG"),
    _i("file_no", "File No.", children=(
        _c("sequential_numbering", "Sequential Numbering", "On"),
        _c("reset_file_number", "Reset File Number", "-"),
    )),
    _i("copyright_information", "Copyright Information", "Off"),
)

# 印刷 p.25（PDF p.27）D3 Set-up 3。
D3_ITEMS = (
    _i("flicker_reduction", "Flicker Reduction", "50Hz"),
    _i("auto_power_off", "Auto Power Off", "1min."),
    _i("select_battery", "Select Battery", "Auto Select/Auto-detect"),
    _i("wireless_memory_card", "Wireless Memory Card", "-"),
    _i("reset", "Reset", "-"),
)

# 印刷 p.25（PDF p.27）D4 Set-up 4。
D4_ITEMS = (
    _i("pixel_mapping", "Pixel Mapping", "-"),
    _i("dust_alert", "Dust Alert", "-"),
    _i("dust_removal", "Dust Removal", "-"),
    _i("sensor_cleaning", "Sensor Cleaning", "-"),
    _i("format", "Format", "-"),
    _i("firmware_info_options", "Firmware Info/Options", "-"),
)

# 印刷 p.25（PDF p.27）E1 Custom Setting 1。
E1_ITEMS = (
    _i("ev_steps", "1. EV Steps", "1/3 EV Steps"),
    _i("sensitivity_steps", "2. Sensitivity Steps", "1 EV Step"),
    _i("meter_operating_time", "3. Meter Operating Time", "10sec."),
    _i("ael_with_af_locked", "4. AE-L with AF Locked", "Off"),
    _i("link_ae_and_af_point", "5. Link AE and AF Point", "Off"),
    _i("auto_ev_compensation", "6. Auto EV Compensation", "Off"),
    _i("bulb_mode_options", "7. Bulb (B) Mode Options", "Type1"),
)

# 印刷 p.26（PDF p.28）E2 Custom Setting 2。
E2_ITEMS = (
    _i("bracketing_order", "8. Bracketing Order", "0 - +"),
    _i("one_push_bracketing", "9. One-Push Bracketing", "Off"),
    _i("wb_adjustable_range", "10. WB Adjustable Range", "Fixed"),
    _i("wb_when_using_flash", "11. WB When Using Flash", "Auto White Balance"),
    _i("awb_in_tungsten_light", "12. AWB in Tungsten Light", "Strong Correction"),
    _i("color_temperature_steps", "13. Color Temperature Steps", "Kelvin"),
    _i("superimpose_af_area", "14. Superimpose AF Area", "On"),
)

# 印刷 p.26（PDF p.28）E3 Custom Setting 3。
E3_ITEMS = (
    _i("afs_setting", "15. AF.S Setting", "Focus-priority"),
    _i("first_frame_afc", "16. 1st Frame Action in AF.C", "Release-priority"),
    _i("action_in_afc", "17. Action in AF.C Continuous", "Focus-priority"),
    _i("hold_af_status", "18. Hold AF Status", "Off"),
    _i("af_with_remote_control", "19. AF with Remote Control", "Off"),
    _i("color_space", "20. Color Space", "sRGB"),
    _i("lcd_panel_illumination", "21. LCD Panel Illumination", "High"),
)

# 印刷 p.26（PDF p.28）E4 Custom Setting 4（22–26 + Reset）。
E4_ITEMS = (
    _i("save_rotation_info", "22. Save Rotation Info", "On"),
    _i("save_menu_location", "23. Save Menu Location", "Reset Menu Location"),
    _i("catch_in_focus", "24. Catch-in Focus", "Off"),
    _i("af_fine_adjustment", "25. AF Fine Adjustment", "Off"),
    _i("using_aperture_ring", "26. Using Aperture Ring", "Disable"),
    _i("reset_custom_functions", "Reset Custom Functions", "-"),
)

# 手册 PDF p.22–28 的 5 个类别（顶部图标顺序）与 14 个页签；B1/C1 单页签，无 B2。
CATEGORIES = (
    {"id": "rec", "title": "Rec. Mode", "glyph": 0, "tabs": ("A1", "A2", "A3", "A4")},
    {"id": "playback", "title": "Playback", "glyph": 1, "tabs": ("B1",)},
    {"id": "movie", "title": "Movie", "glyph": 2, "tabs": ("C1",)},
    {"id": "setup", "title": "Set-up", "glyph": 3, "tabs": ("D1", "D2", "D3", "D4")},
    {"id": "custom", "title": "Custom Setting", "glyph": 4, "tabs": ("E1", "E2", "E3", "E4")},
)

MENU_TABS = {
    "A1": {"category": "rec", "ordinal": 1, "title": "Rec. Mode 1", "pages": "manual print p.20 (PDF p.22)", "items": A1_ITEMS},
    "A2": {"category": "rec", "ordinal": 2, "title": "Rec. Mode 2", "pages": "manual print p.20-21 (PDF p.22-23)", "items": A2_ITEMS},
    "A3": {"category": "rec", "ordinal": 3, "title": "Rec. Mode 3", "pages": "manual print p.21 (PDF p.23)", "items": A3_ITEMS},
    "A4": {"category": "rec", "ordinal": 4, "title": "Rec. Mode 4", "pages": "manual print p.22-23 (PDF p.24-25)", "items": A4_ITEMS},
    "B1": {"category": "playback", "ordinal": 1, "title": "Playback 1", "pages": "manual print p.23-24 (PDF p.25-26)", "items": B1_ITEMS},
    "C1": {"category": "movie", "ordinal": 1, "title": "Movie 1", "pages": "manual print p.23 (PDF p.25)", "items": C1_ITEMS},
    "D1": {"category": "setup", "ordinal": 1, "title": "Set-up 1", "pages": "manual print p.24 (PDF p.26)", "items": D1_ITEMS},
    "D2": {"category": "setup", "ordinal": 2, "title": "Set-up 2", "pages": "manual print p.24-25 (PDF p.26-27)", "items": D2_ITEMS},
    "D3": {"category": "setup", "ordinal": 3, "title": "Set-up 3", "pages": "manual print p.25 (PDF p.27)", "items": D3_ITEMS},
    "D4": {"category": "setup", "ordinal": 4, "title": "Set-up 4", "pages": "manual print p.25 (PDF p.27)", "items": D4_ITEMS},
    "E1": {"category": "custom", "ordinal": 1, "title": "Custom Setting 1", "pages": "manual print p.25 (PDF p.27)", "items": E1_ITEMS},
    "E2": {"category": "custom", "ordinal": 2, "title": "Custom Setting 2", "pages": "manual print p.26 (PDF p.28)", "items": E2_ITEMS},
    "E3": {"category": "custom", "ordinal": 3, "title": "Custom Setting 3", "pages": "manual print p.26 (PDF p.28)", "items": E3_ITEMS},
    "E4": {"category": "custom", "ordinal": 4, "title": "Custom Setting 4", "pages": "manual print p.26 (PDF p.28)", "items": E4_ITEMS},
}

# 扁平页签顺序：A1–A4 → B1 → C1 → D1–D4 → E1–E4 = 14；与 5 个类别顺序一致。
MENU_TAB_ORDER = tuple(code for _cat in CATEGORIES for code in _cat["tabs"])
_CATEGORY_BY_ID = {cat["id"]: cat for cat in CATEGORIES}
_TAB_BY_CATEGORY = {cat["id"]: tuple(cat["tabs"]) for cat in CATEGORIES}

# A1 根页条目（保留 P1 的 ROOT_ITEMS 名称供现有调用；现为 7 项，首项 Exposure Mode 为手册条件项）。
ROOT_ITEMS = A1_ITEMS

# 只读提示（全 ASCII；长度 < 60，保证 480px 提示行不截断）。
NOTICE_ENTER_OTHER = "host demo (P2): read-only catalog row; no host subpage"
NOTICE_READ_ONLY_ROW = NOTICE_ENTER_OTHER
NOTICE_READ_ONLY_CHILD = "host demo (P2): read-only item; manual example only"
NOTICE_READ_ONLY_MOVE = "host demo (P2): read-only catalog; value not changed"
NOTICE_RAW_ONLY = "host demo (P2): RAW File Format is example-only (PEF)"


def item_default_display(item):
    """只读目录行的默认显示：组→N subitems；否则 'default'；无→'-'。"""
    if item.get("children"):
        return "%d subitems" % len(item["children"])
    return str(item.get("default", "-"))


def root_values(host_params=None):
    """A1 根页各行的当前显示值（字符串）。保持 P1 口径：capture 跟 HostParams.format+ pixels；hdr 跟 filter；其余示例。"""
    out = {it["id"]: it.get("value", it.get("default", "-")) for it in ROOT_ITEMS}
    if host_params is not None:
        try:
            out["capture"] = "%s %s" % (host_params.value("format"), host_params.value("jpeg_pixels"))
            out["hdr"] = str(host_params.value("filter"))
        except Exception:
            pass
    return out


def submenu_values(host_params):
    """Image Capture Settings 四行的显示值：前三项=HostParams，最后 RAW File Format=PEF 示例。"""
    vals = []
    for it in SUBMENU_ITEMS:
        key = it.get("host_key")
        if key:
            vals.append(str(host_params.value(key)))
        else:
            vals.append(str(it.get("value", "")))
    return vals


def tab_values(tab_code, host_params=None):
    """一个页签根页各行的显示值：A1 用 root_values(HostParams)；其余目录给默认/组子项数。"""
    if tab_code not in MENU_TABS:
        raise ValueError("未知菜单页签 %r" % (tab_code,))
    if tab_code == "A1":
        return root_values(host_params)
    out = {}
    for it in MENU_TABS[tab_code]["items"]:
        out[it["id"]] = item_default_display(it)
    return out


def detail_children(tab_code, item_id):
    """返回只读目录子项 tuple；找不到/无子项返回空 tuple。"""
    tab = MENU_TABS.get(tab_code)
    if not tab:
        return ()
    for it in tab["items"]:
        if it["id"] == item_id:
            if it.get("submenu"):
                return ()
            return tuple(it.get("children") or ())
    return ()


def detail_values(tab_code, item_id):
    return [str(ch.get("default", "-")) for ch in detail_children(tab_code, item_id)]


def category_for_tab(tab_code):
    return _CATEGORY_BY_ID[MENU_TABS[tab_code]["category"]]


class HostMenuModel:
    """菜单状态：root（14 页签 × 目录行）⇄ image_capture（4 项可调）⇄ detail（只读子项）；纯数据，不依赖 Tk/PIL。"""

    def __init__(self, layer=ROOT_LAYER, root_index=0, sub_index=0, tab="A1"):
        if layer not in LAYERS:
            raise ValueError("未知菜单层: %r" % (layer,))
        if layer == DETAIL_LAYER:
            raise ValueError("detail 层需用 enter() 进入（需要父条目）")
        if tab not in MENU_TABS:
            raise ValueError("未知菜单页签: %r" % (tab,))
        if layer == SUBMENU_LAYER and tab != "A1":
            raise ValueError("Image Capture Settings 子菜单只存在于 A1")
        self.layer = layer
        self.tab_code = tab
        self.root_index = int(root_index) % len(MENU_TABS[tab]["items"])
        self.sub_index = int(sub_index) % len(SUBMENU_ITEMS)
        self.detail_item_id = None
        self.detail_index = 0
        self.notice = ""

    # ---- 元数据 ----
    def current_tab(self):
        return MENU_TABS[self.tab_code]

    def current_category(self):
        return category_for_tab(self.tab_code)

    def category_tabs(self):
        return _TAB_BY_CATEGORY[self.current_category()["id"]]

    def tab_ordinal(self):
        return self.category_tabs().index(self.tab_code) + 1

    def tab_count(self):
        return len(self.category_tabs())

    def root_items(self):
        return self.current_tab()["items"]

    def detail_children(self):
        if self.layer != DETAIL_LAYER or not self.detail_item_id:
            return ()
        return detail_children(self.tab_code, self.detail_item_id)

    def current_item(self):
        if self.layer == ROOT_LAYER:
            return self.root_items()[self.root_index]
        if self.layer == SUBMENU_LAYER:
            return SUBMENU_ITEMS[self.sub_index]
        return self.detail_children()[self.detail_index]

    # ---- 导航 ----
    def switch_tab(self, delta):
        """仅 root：4WL(-1)/4WR(+1) 按扁平 14 页签循环（跨类别）；重置选中行/提示；返回新页签码。"""
        if self.layer != ROOT_LAYER:
            return None
        pos = MENU_TAB_ORDER.index(self.tab_code)
        self.tab_code = MENU_TAB_ORDER[(pos + int(delta)) % len(MENU_TAB_ORDER)]
        self.root_index = 0
        self.sub_index = 0
        self.detail_item_id = None
        self.detail_index = 0
        self.notice = ""
        return self.tab_code

    def move(self, delta):
        """上下移动（循环）；清掉上一条提示。返回新选中下标。"""
        step = int(delta)
        if self.layer == ROOT_LAYER:
            n = len(self.root_items())
            self.root_index = (self.root_index + step) % n
            idx = self.root_index
        elif self.layer == SUBMENU_LAYER:
            self.sub_index = (self.sub_index + step) % len(SUBMENU_ITEMS)
            idx = self.sub_index
        else:
            n = len(self.detail_children())
            self.detail_index = (self.detail_index + step) % n
            idx = self.detail_index
        self.notice = ""
        return idx

    def enter(self):
        """4WOK。root：Image Capture Settings→submenu；有组子项→detail；否则 no-subpage 提示。
        submenu：确认并回 root；detail：只读提示、留在原只读页。"""
        if self.layer == ROOT_LAYER:
            item = self.root_items()[self.root_index]
            if item.get("submenu") == SUBMENU_LAYER:
                self.layer = SUBMENU_LAYER
                self.sub_index = 0
                self.detail_item_id = None
                self.notice = ""
                return "submenu"
            if item.get("children"):
                self.layer = DETAIL_LAYER
                self.detail_item_id = item["id"]
                self.detail_index = 0
                self.notice = ""
                return "detail"
            self.notice = NOTICE_ENTER_OTHER
            return "notice"
        if self.layer == SUBMENU_LAYER:
            label = SUBMENU_ITEMS[self.sub_index]["label"]
            self.layer = ROOT_LAYER
            self.detail_item_id = None
            self.notice = "confirmed (host demo): %s" % label
            return "confirm"
        self.notice = NOTICE_READ_ONLY_CHILD
        return "readonly"

    def back(self):
        """MENU。子页/只读页→取消/返回 root（返回 'root'）；root→退出（'exit'）。"""
        if self.layer != ROOT_LAYER:
            self.layer = ROOT_LAYER
            self.detail_item_id = None
            self.detail_index = 0
            self.notice = ""
            return "root"
        return "exit"

    def adjust(self, host_params, delta):
        """子页 4WL(-1)/4WR(+1)：前三项 step HostParams；RAW 仅提示；detail 只读写提示不改值。"""
        if self.layer == DETAIL_LAYER:
            self.notice = NOTICE_READ_ONLY_MOVE
            return False
        if self.layer != SUBMENU_LAYER:
            return False
        item = SUBMENU_ITEMS[self.sub_index]
        key = item.get("host_key")
        if not key:
            self.notice = NOTICE_RAW_ONLY
            return False
        changed = bool(host_params.step(key, 1 if int(delta) > 0 else -1))
        self.notice = "%s: %s" % (item["label"], host_params.value(key))
        return changed
