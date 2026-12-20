# -*- coding: utf-8 -*-
"""手册示意屏（路线 A）：按 K-3 II 官方手册的字段表/版式做 Status Screen / Control Panel 的宿主复刻（宿主绘制）。

来源（本机 `_analysis/refs/k-3-2.pdf`，不入 git；**页码双标：印刷页（PDF 页 = 印刷 + 2）**）：
  * 印刷 p.10（PDF p.12）「Monitor Display / Status Screen」：26 个字段 + 示意画面；
  * 印刷 p.12（PDF p.14）「Control Panel」：28 个字段 + 3 套模式画面；**m73 A 模式（A mode）24/28 字段近似版式**（1–22,27,28；23–26 属 C 模式未画）；**m76 补 Live View 面板 24/28（#16/#17 不同）与 C 模式面板 20/28（不画 5,10–14,19,22）**；
  * 印刷 p.11（PDF p.13）「Live View（Standard Information Display）」：26 个字段 + 示意画面（m50）；
  * 印刷 p.9（PDF p.11）「Names and Functions of Working Parts」：按键正式名称。
  * 逐项对照见 `_analysis/m47_routea_manual_next.md` §3；m48（2026-12-17）据此把 28 项/26 项改成手册原文，
    把 Control Panel 的「版式复刻」措辞改正为「字段索引格（非手册版面）」（历史）；**m73 起改成 A 模式 24/28 字段的近似版式**。

诚实边界（读前必看）：
  * 这是**宿主绘制**的近似示意：字段/版式/示例值来自手册示意图与手册文字，
    **不是固件像素**，也不是可达的固件 UI（v17.1 §2.2：稳态 60M 条 14 个界面站点 0 命中）。
  * Status Screen 是手册 印刷 p.10（PDF p.12）画面的**近似版式**（26 个字段名取手册原文；**m59 起 26 项全部**
    有近似图形/文字：补上 #3 Digital Filter/HDR/Pixel Shift 的顶栏画板+斜笔、#21 Drive Mode 的右簇顶部取景框、
    #24 Custom Image 的右簇右侧照片+六边徽记；`STATUS_LIST_ONLY = ()`）。不是像素级，也不是真机截图。
    按手册 p.12 编号图：#2 AE Lock = 顶栏星标、#26 Operation guide… = 右下卡图标+2000、#11 EV 补偿 = EV 框左上方框 ±（m59 加框/斜分）；
    #14/#23 不换位：页图编号引线称 #14 在左框、#23 在中央，但图内中央写着 SPOT（AE Metering 示例值）——
    编号与可见文字互相矛盾；本实现按可见内容归属（SPOT=AE Metering 放在右簇、AF 靶框在左框）。
    （m55 独立审查更正 #2/#26；m59 补 #3/#21/#24 后无只列名项。）
    Control Panel 画面自 **m73** 起是**A 模式（A mode）24/28 字段近似版式**；**m76** 加 **Live View 面板**（24/28；与 A 同 rect 布局，仅 #16/#17 不同）与 **C 模式面板**（20/28；不画 5,10–14,19,22；无宽值行；#23 高亮推断）。三屏并集 28 字段，不是任一屏 28/28；旧 4×7 索引格为历史。
  * 数值（P / 1/4000 / F5.6 / ISO 12800 / +1.0 / 12345 / 2000 …）是**手册示例**（印刷 p.10/PDF p.12 画面），
    不是从机器状态读出的拍摄参数（模拟器的拍摄链路不可达）。
  * Live View（m50）**没有真实取景画面**：模拟器没有相机输入/成像链路；画面是带 "LIVE VIEW placeholder"
    字样的渐变占位，外面只叠了按手册 印刷 p.11（PDF p.13）的 26 字段/示例值做的近似 HUD，不是取景、不是固件像素。
  * 按 DISP（内部键名 KEY8F，固件开关名 DISP）三态循环：Status Screen → Control Panel →
    Shooting Info Display selection（m49）。选择屏取自手册 印刷 p.13（PDF p.15）的取景器 4 选项版
    （缩略图在印刷 p.10/PDF p.12），**只显示**：C/D 选择、E 确认未实现，不绑其它键假选择。
    这是按「DISP = 显示切换」做的**界面行为演示**，不是固件行为；手册里选择屏是 G(INFO) 进入，
    DISP 是否等同手册 INFO 键尚未实机证实。
  * m50：--realscreen 键条另加 **LIVE** 宿主演示键（不是手册的 K 键；来自固件矩阵 group0 位7 / 开关 0x06
    的 CSwitchTestMode 名 LIVE）→ 进入/退出 Live View 页。仍然只是界面演示。
  * v34.0：键条 **13 键 2 行（7+6）**（+4WU/4WD，紧接 4WL/4WR/4WOK）为宿主菜单上下选提供按键；
    其余旧键语义不变。主窗常驻图例因新增 MENU/4WU/4WD 说明略增高（2560×1440 仍全放下）。
  * v34.0：KEY90(MENU) 在 --realscreen 的 status/panel/select/liveview 页进入 **宿主演示菜单**。
  * v35.0 Phase B（Menu P2）：菜单扩为手册「Menu List」印刷 p.20–26（PDF p.22–28）的 **5 类 14 页签只读目录**
    （Rec. Mode A1–A4 / Playback B1 / Movie C1 / Set-up D1–D4 / Custom Setting E1–E4；91 顶层行 + 60 组内行，
    含 E-Dial 12 曝光模式行 + Rotation Direction、D1 LCD Display、A3 Live View 的 Composition Adjust.，m106 PDF 复核）；根页 4WL/4WR 切页签；
    A1 的 Image Capture Settings 子菜单 4 项仍接 HostParams（前三项可调；RAW 仅 PEF 示例）；其它组的只读子项
    由 4WOK 打开；Playback 内 MENU 也进菜单（从 B1 起，退出回原回放页）。图标型/长句默认值以 ASCII 摘要或 "-" 表示
    （Language/W = 印刷 Language/言語 的 ASCII 占位）；**仍是宿主演示菜单：非真机菜单树、非固件像素/非实时相机设置**。
  * m60：--realscreen 旧键条 **11 键 2 行**（+ 宿主演示键 PLAY + 4WL/4WR/4WOK）→ Playback 组（手册 印刷
    p.14–15 / PDF p.16–17）：Standard / 5 项 selection 浮层 / Histogram Brightness·RGB / No Information；
    **回放画面全部是占位**（非已拍图像、非手册照片）；PLAY 不是真机 Playback(3) 键；Playback 内 DISP 开/关
    浮层是宿主演示 INFO(G)（未证实）；4WL/4WR/4WOK = 宿主 ◀/▶/OK 演示（矩阵键真实采样）。
  * m61：Detailed Information Display 的 **Still 两页**（Still p1 1–38 = 38 项 + Page 2 43–50 = 8 项 = 46 项；
    50 字段是 Still46+Movies28 的并集，不是一屏）：图标/值按手册图近似（自绘），数值为手册示例，照片占位。
    字段原文 `DETAILED_ITEMS` / 编号集 `DETAILED_STILL_IDS` 等；Movies 28 项（39–42）在 m62。
  * 全部像素由 PIL 画（不调用固件、不碰 Cpu）→ 不改变零补丁/固件零改动基线。
"""

import os

from PIL import Image, ImageDraw, ImageFont

from .hostparams import HostParams, PARAM_SPECS, STATUS_NOTE_FIELDS
from .hostdials import HostDials, DIAL_ORDER
from .hostmenu import (ROOT_LAYER, SUBMENU_LAYER, DETAIL_LAYER, LAYERS as MENU_LAYERS,
                       MENU_TABS, MENU_TAB_ORDER, SUBMENU_ITEMS, HostMenuModel,
                       submenu_values as hostmenu_submenu_values, tab_values as hostmenu_tab_values,
                       detail_children as hostmenu_detail_children, detail_values as hostmenu_detail_values,
                       category_for_tab as hostmenu_category_for_tab)

W, H = 480, 320
BG = (15, 15, 15)
PANEL = (26, 26, 26)
EDGE = (92, 92, 92)
TEXT = (240, 240, 240)
DIM = (170, 170, 170)
ORANGE = (255, 190, 80)

CAPTION = (
    "背屏：K-3 II 状态屏 · 按官方手册 印刷 p.10（PDF p.12）版式近似复刻"
    "（宿主绘制 · 数值为手册示例，非固件像素）"
)
CAPTION_PANEL = (
    "背屏：K-3 II 控制面板（A 模式）· 按官方手册 印刷 p.12（PDF p.14）A 模式画面近似复刻"
    "（宿主绘制 · 24/28 字段；23–26 属 C 模式未画 · 数值为手册示例 · 非固件像素）"
)
# m76：手册 p.14 的另两套 Control Panel（同页三图；4WL/4WR 在 panel 页循环 = 宿主演示，不是真机切面板键）
CAPTION_PANEL_LV = (
    "背屏：K-3 II 控制面板（Live View 拍摄面板）· 按官方手册 印刷 p.12（PDF p.14）Live View 面板近似复刻"
    "（宿主绘制 · 24/28 字段；23–26 未画 · 4WL/4WR 切变体为宿主演示 · 数值为手册示例 · 非固件像素）"
)
CAPTION_PANEL_C = (
    "背屏：K-3 II 控制面板（C 模式）· 按官方手册 印刷 p.12（PDF p.14）C 模式面板近似复刻"
    "（宿主绘制 · 20/28 字段；不画 5/10–14/19/22 · 4WL/4WR 切变体为宿主演示 · 数值为手册示例 · 非固件像素）"
)
PANEL_VARIANTS = ("A", "LV", "C")
PANEL_CAPTIONS = {"A": CAPTION_PANEL, "LV": CAPTION_PANEL_LV, "C": CAPTION_PANEL_C}

# v27.0：Control Panel 宿主联动（只覆盖 changed 的 host 参数对应格；默认无 override → 原渲染逐字节不变）
PANEL_HOST_FIELD_BY_VARIANT = {
    "A": {"focus": 16, "format": 19, "filter": 9, "jpeg_pixels": 20, "jpeg_quality": 20},
    "LV": {"format": 19, "filter": 9, "jpeg_pixels": 20, "jpeg_quality": 20},
    "C": {"exposure_mode": 23, "filter": 9},
}
PANEL_HOST_FIELD_LABELS = {"focus": "AF Mode", "format": "File Format", "filter": "HDR Capture",
                           "exposure_mode": "Exposure Setting", "jpeg_pixels": "JPEG Pixels",
                           "jpeg_quality": "JPEG Quality"}
PANEL_C_MODE_PROGRAM = {"P": "Program AE", "Sv": "Sensitivity Priority", "Tv": "Shutter Priority",
                        "Av": "Aperture Priority", "TAv": "Shutter & Aperture Priority",
                        "M": "Manual Exposure", "B": "Bulb", "X": "Flash X-Sync"}


def panel_host_fields(variant, overrides):
    """v27.0：该面板变体实际覆盖哪些 host 参数→字段号（仅 overrides 中且属变体映射；默认 {}）。"""
    mapping = PANEL_HOST_FIELD_BY_VARIANT.get(str(variant), {})
    if not overrides:
        return {}
    return {k: mapping[k] for k in mapping if k in overrides}


def panel_host_caption(variant, caption, overrides):
    """v27.0：面板 caption；有宿主改值格时追加说明，无覆盖原样返回（默认 byte 不变）。"""
    fields = panel_host_fields(variant, overrides)
    if not fields:
        return caption
    names = " / ".join(PANEL_HOST_FIELD_LABELS.get(k, k) for k in fields)
    return caption + " · 宿主改值格：" + names + "（仅 changed 项覆盖手册示例）"

# v22：窗口内常驻「按键说明」的图例（逐键写清作用 + 哪些键在当前示意屏无动作；非真机键义）+ 屏幕图形不可点提示
REALSCREEN_KEY_LEGEND = (
    "DISP/KEY8F：Status → Control Panel → Shooting Info Display selection → Status 三态循环。\n"
    "MENU（KEY90）：Status / Control Panel / selection / Live View 页进入宿主演示菜单（A1 起）；Playback 内也进入（B1 起，退出回原回放页/movie caption）；根页再按退出回原页（宿主演示/非真机菜单树/非固件像素）。\n"
    "LIVE：进/出 Live View 页（占位 HUD；宿主演示入口，不是真机 K 键）。  PLAY：进/出 Playback 组（宿主演示键，不是真机回放键）。\n"
    "4WU 上 / 4WD 下：菜单选行/detail 选子项（仅菜单页）。4WL 左 / 4WR 右：Control Panel 切 A/LV/C；菜单根页切 14 页签，子菜单改值（File Format/JPEG Pixels/JPEG Quality 接宿主参数；RAW 仅 PEF 示例），detail 仅提示只读；Playback 浮层移高亮、Histogram 切 Brightness↔RGB、Detailed Still 翻页。  4WOK：根页进 Image Capture Settings 子菜单/打开只读 detail/无子项提示；子菜单确认；Playback 浮层确认。\n"
    "AF / S1 半按 / S2 全按 / KEY91：直读键；在 realscreen 示意页无页面动作（AF 未接、S1/S2 快门键、KEY91 仅 Playback Detailed 页切 Still/Movies 示例）。\n"
    "注意：屏幕上的弧线仍是手册图元（装饰，不可点）；请用下方「虚拟前/后拨轮」与「参数调节（宿主演示）」：拨轮目标各自 ◀/▶ 循环 16 项，滚轮/横向拖动旋转，轮心=重置所控参数。\n"
    "曝光模式：拨轮目标按手册 A4 E-Dial Programming 默认表自动套用（宿主简化：P 前快门/后光圈；Sv 后 ISO；Tv 前快门；Av 后光圈；TAv/M 前后；B/X 后光圈；M 绿键未做），可再手动改。\n"
    "快捷键（宿主；主窗/面板有焦点时）：F5 抓一帧 · F6 浮动屏幕 · F7 机身窗 · F8 控制窗 · [ / ] 前拨轮 · , / . 后拨轮 · Ctrl+R 恢复手册示例 · F9 界面配色 · F10 整理窗口 · F11 机身面（只驱动宿主功能，不向固件发键）。"
)

# ---- m49：Shooting Info Display selection（手册 印刷 p.13 / PDF p.15）----------------
# 手册原文（txt 1002–1045）：
#   When shooting with the viewfinder（4 项；本实现画的版本 —— 缩略图在 印刷 p.10/PDF p.12）
#   When shooting with Live View（2 项；手册只有文字表、没有画面；仅存常量，不画、不做假选择）
INFO_SELECT_VIEWFINDER = ("Status Screen", "Electronic Level", "Display Off", "Electronic Compass")
INFO_SELECT_LIVEVIEW = ("Standard Information Display", "No Information Display")
CAPTION_SELECT = (
    "背屏：Shooting Info Display selection · 按官方手册 印刷 p.13（PDF p.15）取景器 4 选项示意"
    "（宿主绘制 · 仅显示、未实现 C/D/E 选择 · 非固件像素）"
)

# ---- m50：Live View（Standard Information Display；手册 印刷 p.11 / PDF p.13）----------
# 26 个字段原文（m47 §2.2；txt 688–750）
LIVEVIEW_ITEMS = (
    "Exposure Mode", "Flash Mode", "Drive Mode", "White Balance", "Custom Image",
    "Digital Filter/HDR Capture/Pixel Shift Resolution", "Wireless LAN status",
    "GPS positioning status", "AE Metering", "Shake Reduction/Horizon Correction/Movie SR",
    "Battery level", "Temperature warning", "Electronic Level (horizontal tilt)",
    "Electronic Level (vertical tilt)", "Histogram", "EV Compensation", "EV bar scale",
    "Operation guide", "AE Lock", "Shutter speed", "Aperture value", "Sensitivity",
    "File Format", "Card slot number in use", "Image storage capacity",
    "Face detection frame (when [Contrast AF] is set to [Face Detection])",
)
# 手册 p.13 画面的示例值（只用于版式示意，不是机内状态）
LIVEVIEW_EXAMPLE = {
    "exposure_mode": "P", "wb": "AWB", "filter": "HDR AUTO", "shutter": "1/2000",
    "aperture": "F2.8", "iso": "1600", "iso_auto": "ISO AUTO", "capacity": "99999",
    "ev": "+1.7EV", "ev_bar": "±0EV", "format": "RAW",
}
# v23.0：白平衡长名在 LV 顶栏（x86..，star/filter 前）放不下时的短写；未列出的值原样。
LIVEVIEW_WB_SHORT = {"DAYLIGHT": "DAY", "FL-DAY": "FL-D", "FL-WHITE": "FL-W",
                      "FL-COOL": "FL-C", "FL-WARM": "FL-WW", "TUNGSTEN": "TUNG"}
CAPTION_LIVEVIEW = (
    "背屏：Live View（Standard Information Display）· 按官方手册 印刷 p.11（PDF p.13）近似复刻"
    "（宿主绘制 · Live 画面为占位示意、非真实取景 · 数值为手册示例 · 非固件像素）"
)

# ---- m60：Playback Mode（手册 印刷 p.14–15 / PDF p.16–17；进入 印刷 p.36/PDF p.38）-----------
# 5 种回放显示模式原文（Playback Mode 表，txt 1099–1123）
PB_DISPLAY_MODES = (
    "Standard Information Display", "Detailed Information Display",
    "Histogram Display", "RGB Histogram Display", "No Information Display",
)
# 内部页面名，与 PB_DISPLAY_MODES 下标一一对应（0→pb_std … 4→pb_none）；1 = pb_detail（m61 真页；m60 时曾为 stub）
PB_MODE_PAGES = ("pb_std", "pb_detail", "pb_hist", "pb_hist_rgb", "pb_none")
# Histogram Display 14 字段原文（txt 1457–1486）
PB_HIST_ITEMS = (
    "Histogram (Brightness)", "Switch RGB histogram/Brightness histogram", "Protect setting",
    "Card slot number in use", "Folder number-File number", "Save RAW Data", "File Format",
    "Shutter speed", "Aperture value", "Sensitivity", "EV Compensation",
    "Histogram (R)", "Histogram (G)", "Histogram (B)",
)
# 手册 印刷 p.14（PDF p.16）Playback 画面示例值（只用于版式示意，不是机内状态/不是已拍图像）
PB_STD_EXAMPLE = {
    "frame": "1", "file": "100-0001", "badge1": "AEL", "badge2": "RAW",
    "shutter": "1/2000", "aperture": "F2.8", "iso": "ISO 200", "ev": "+0.3", "format": "JPEG",
}
# 手册 印刷 p.15（PDF p.17）Histogram 画面示例值
PB_HIST_EXAMPLE = {
    "badge_raw": "AEL RAW", "rgb_badge": "RGB", "file": "100-0001",
    "shutter": "1/2000", "aperture": "F2.8", "iso": "ISO 200", "ev": "+0.3", "format": "JPEG",
}
CAPTION_PB_STD = (
    "背屏：Playback Mode（Standard Information Display）· 按官方手册 印刷 p.14（PDF p.16）示意"
    "（宿主绘制 · 回放画面为占位、非拍摄图像 · 数值为手册示例 · 非固件像素）"
)
CAPTION_PB_SELECT = (
    "背屏：Playback Info Display selection · 按官方手册 印刷 p.14（PDF p.16）5 项示意（宿主绘制）"
    "（浮层：◀/▶ 选择、OK 确认的宿主演示；回放画面为占位、非拍摄图像 · 非固件像素）"
)
CAPTION_PB_NONE = (
    "背屏：Playback Mode（No Information Display）· 手册 印刷 p.14（PDF p.16）文字表（宿主绘制）"
    "（仅回放画面占位、非拍摄图像 · 非固件像素）"
)
CAPTION_PB_HIST = (
    "背屏：Playback Mode（Histogram Display / RGB Histogram Display）· 按官方手册 印刷 p.15（PDF p.17）示意"
    "（宿主绘制 · 回放画面为占位 · 直方图为示意柱、非测量 · 数值为手册示例 · 非固件像素）"
)

# ---- m61：Detailed Information Display（Still 两页 = 46 项；手册 印刷 p.14–15 / PDF p.16–17）-----------
# 50 字段原文（txt 1152–1456；设计报告 m59_playback_design.md §5 逐项核对 50/50）。并集结构：
#   Still p1 1–38（38 项） + Still Page 2 43–50（8 项） = 46 项（m61）；
#   Movies 28 项（含 39–42）= m62；三组并集恰为 1..50，不是一屏 50 项。
DETAILED_ITEMS = (
    "Captured image", "Rotation information", "Exposure Mode",
    "Digital Filter", "Transferred via wireless LAN", "Protect setting",
    "Card slot number in use", "Folder number-File number", "Drive Mode",
    "Flash Mode", "Flash Exposure Compensation", "Color Moiré Correction",
    "Shutter speed", "Aperture value", "Shake Reduction/Horizon Correction/Movie SR",
    "Sensitivity", "EV Compensation", "Focus Method",
    "AE Metering", "Focusing area (AF point)", "White Balance",
    "White Balance fine-tuning", "HDR Capture/Pixel Shift Resolution/AA Filter Simulator", "Lens focal length",
    "File Format", "JPEG Recorded Pixels/Movie Recorded Pixels", "JPEG Quality",
    "Color Space", "Highlight Correction", "Shadow Correction",
    "Distortion Correction", "Peripheral Illumination Correction", "Lateral Chromatic Aberration Adjustment",
    "Diffraction Correction", "Color Fringe Correction", "Custom Image setting",
    "Custom Image parameters", "Shooting date and time", "Length of time of the recorded movie",
    "Recording Sound Level", "Sound", "Framerate",
    "Altitude", "Lens direction", "Latitude",
    "Longitude", "Universal Coordinated Time", "Tampered image warning",
    "Photographer", "Copyright Holder",
)
DETAILED_STILL_P1_IDS = tuple(range(1, 39))
DETAILED_PAGE2_IDS = (43, 44, 45, 46, 47, 48, 49, 50)
DETAILED_STILL_IDS = DETAILED_STILL_P1_IDS + DETAILED_PAGE2_IDS      # 46
DETAILED_MOVIE_IDS = (1, 3, 4, 5, 6, 7, 8, 9, 13, 14, 15, 16, 17, 19, 21, 22,
                      24, 25, 26, 29, 35, 36, 37, 38, 39, 40, 41, 42)   # 28；m62 渲染
DETAILED_STILL_EXAMPLE = {
    "mode": "P", "shift": "SHIFT", "filter": "FILTER", "file": "100-0001",
    "flash_ec": "+1.0", "shutter": "1/2000", "aperture": "F2.8", "focus": "AF.S",
    "iso": "1600", "ev": "+1.5", "metering": "SPOT", "wb": "5000K", "wb_fine": "G1A1",
    "hdr": "HDR AUTO", "focal": "55.0mm", "format": "JPEG", "pixels": "24M",
    "color_space": "sRGB", "date": "05/05/2015", "time": "10:30 AM",
    "altitude": "0m", "direction": "123°", "latitude": "N 36°45.410'",
    "longitude": "W140°02.000'", "utc_date": "05/05/2015", "utc_time": "10:00:00",
    "photographer": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "warning": "123456",
}
CAPTION_PB_DETAIL = (
    "背屏：Playback Mode（Detailed Information Display · Still）· 按官方手册 印刷 p.14–15（PDF p.16–17）版式近似示意"
    "（宿主绘制 · 回放画面为占位、非拍摄图像 · 数值为手册示例 · 非固件像素；Still p1+Page2 共 46 项）"
)
# m62：Movies 变体（手册 印刷 p.14–15 / PDF p.16–17 的 Movies 页；28 项，含 39–42）
DETAILED_MOVIE_EXAMPLE = {
    "file": "100-0001", "duration": "10'10\"", "shutter": "1/125", "aperture": "F8.0",
    "iso": "1600", "ev": "0.0", "wb": "5000K", "wb_fine": "G1A1", "focal": "55.0mm",
    "format": "Movie", "pixels": "FHD", "framerate": "30p",
    "audio_auto": "AUTO", "sound_l": "L", "sound_r": "R",
    "date": "05/05/2015", "time": "10:30 AM",
}
CAPTION_PB_DETAIL_MOVIE = (
    "背屏：Playback Mode（Detailed Information Display · Movies）· 按官方手册 印刷 p.14–15（PDF p.16–17）版式近似示意"
    "（宿主绘制 · 回放画面为占位、非拍摄图像 · 数值为手册示例 · 非固件像素；Movies 28 项，KEY91 切 Still/Movies 为宿主示例）"
)
# v34.0/v35.0：宿主演示 Menu 页（版式印刷 p.19/PDF p.21；P2 目录来自印刷 p.20–26/PDF p.22–28；非真机菜单树/非固件像素）
CAPTION_MENU = (
    "背屏：宿主演示菜单 Menu P2 · 手册 印刷 p.19/PDF p.21 版式 + 印刷 p.20–26/PDF p.22–28 5 类 14 页签目录"
    "（宿主绘制 · 仅 Image Capture Settings 可调 · 非固件像素/非真机菜单树/非实时相机设置）"
)

STATUS_ITEMS = (
    "Exposure Mode", "AE Lock", "Digital Filter/HDR Capture/Pixel Shift Resolution",
    "Wireless LAN status", "GPS positioning status", "Shake Reduction/Horizon Correction",
    "Battery level", "E-dial guide", "Shutter speed", "Aperture value",
    "EV Compensation/Exposure Bracketing", "EV bar scale", "Sensitivity", "AE Metering",
    "Focus Method", "Card slot number", "File Format", "Image storage capacity",
    "Flash Exposure Compensation", "White Balance fine-tuning", "Drive Mode", "White Balance",
    "Focusing area (AF point)", "Custom Image", "Flash Mode",
    "Operation guide, and number of shots during Multi-exposure, Interval Shooting or Interval Composite",
)

# 手册 印刷 p.12（PDF p.14）Control Panel 的 28 项字段表原文（去页码；m47 §3.3 / txt 805–992）。
# m48（2026-12-17）按 m47 审计逐项换回原文：旧表的「漏 6 / 混 5 项非面板项 / #9#10 对调 / #20 拆两槽 /
# 多处截短」全部改正。这只是字段名单；**m73 起画面按 A 模式（A mode）24/28 字段近似版式**（1–22,27,28；23–26 属 C 模式未画）。
PANEL_ITEMS = (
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

# 手册 印刷 p.10（PDF p.12）状态屏画面上的示例值（只用于版式示意，不是机内状态）
STANDBY_EXAMPLE = {
    "exposure_mode": "P", "user": "USER1", "hyper": "HYPER",
    "shutter": "1/4000", "aperture": "F 5.6", "iso": "12800", "iso_auto": "AUTO",
    "ev": "+1.0", "metering": "SPOT", "focus": "AF.S", "wb": "AWB",
    "wb_fine": "WB G1 A1", "raw": "12345", "jpeg": "12345", "capacity": "2000",
}

# m53/m56/m59（诚实清单）：状态屏 26 项里，本近似画面**只列名、没有对应图形/文字**的字段。
# m53 初版 5 项（错）→ m55 审查后 m56 更正为 3 项 → m59 补上 #3/#21/#24 的近似图形后为 **0 项**（26/26 均有呈现）。
# 各项对应（按手册 印刷 p.10（PDF p.12）编号图）：
#   #2 AE Lock = 顶栏星标；#3 = 星标后的画板+斜笔（m59 `_filter_pad`）；
#   #21 Drive Mode = 右簇顶部取景框图元（m59 `_drive_icon`）；#24 Custom Image = 右簇右侧照片+六边徽记（m59 `_custom_image_icon`）；
#   #26 Operation guide… = 右下卡图标 + 2000；#11 EV 补偿 = EV 框左上小方框 ±（m59 加框/斜分）+ EV 条（无数值；+1.0 属 #19）；
#   #14 AE Metering(SPOT) = 右簇顶部文本；#23 Focusing area = 右簇中央框（左框对焦图标保留；位置关系近似）。
STATUS_LIST_ONLY = ()


def _font(size):
    """Windows 自带 Arial Bold；缺字时退回 PIL 默认 bitmap 字体（不引入第三方字体依赖）。"""
    windir = os.environ.get("WINDIR", r"C:\Windows")
    for name in ("arialbd.ttf", "segoeuib.ttf", "arial.ttf"):
        fp = os.path.join(windir, "Fonts", name)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _text(d, xy, s, size=14, fill=TEXT, anchor="la"):
    d.text(xy, str(s), font=_font(size), fill=fill, anchor=anchor)


# ---- v23.0：Status 顶部 host 注记（只对『无独立文本字段』的 7 项 changed 才画；默认不画）----
def _host_note_text(ex):
    """返回 changed 的宿主注记正文；全为默认值时返回空串（→ 默认像素不变）。"""
    parts = []
    for key, tag in STATUS_NOTE_FIELDS:
        v = ex.get(key)
        if v is None:
            continue
        if str(v) != PARAM_SPECS[key]["default"]:
            parts.append("%s %s" % (tag, v))
    return " · ".join(parts)


def _wrap_host_note(d, font, full, sep, maxw):
    words = full.split(sep)
    lines, cur = [], ""
    for w in words:
        cand = w if not cur else cur + sep + w
        try:
            wpx = d.textlength(cand, font=font)
        except Exception:
            wpx = len(cand) * 4
        if cur and wpx > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def _draw_host_note(d, note, width=W):
    """把 host 注记折行画在 Status 顶部空区（x 132.. 右侧留白，避开 filter pad / wifi）；无注记不画。

    正常 Windows 字体：用 ` · ` 分隔，最多 2–3 行；无字体回退（位图较宽）时改用空格紧凑排版，
    保证 7 项全 changed 也能在 3 行内放下（不截断字段）。"""
    if not note:
        return
    font = _font(7)
    maxw = max(80, width - 132 - 140)      # 右端留 ~8px，避开 wifi 弧线（x≈348 起）
    lines = _wrap_host_note(d, font, "host demo · " + note, " · ", maxw)
    if len(lines) > 3:
        lines = _wrap_host_note(d, font, "host demo " + note.replace(" · ", " "), " ", maxw)
    for i, line in enumerate(lines[:4]):
        _text(d, (132, i * 9), line, 7, DIM)


def _box(d, box, radius=6, fill=PANEL, outline=EDGE, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _sparkle(d, cx, cy, r=7, fill=TEXT):
    d.polygon([(cx, cy - r), (cx + 2, cy - 2), (cx + r, cy), (cx + 2, cy + 2),
               (cx, cy + r), (cx - 2, cy + 2), (cx - r, cy), (cx - 2, cy - 2)], fill=fill)


def _dial(d, cx, cy, r=11, fill=DIM):
    """e-dial 示意：半圆弧 + 刻度。"""
    d.arc((cx - r, cy - r, cx + r, cy + r), 200, 340, fill=fill, width=2)
    for ang in (215, 240, 270, 300, 325):
        import math
        a = math.radians(ang)
        d.line((cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a),
                cx + (r + 1) * math.cos(a), cy + (r + 1) * math.sin(a)), fill=fill, width=1)


def _battery(d, x, y, pct=80):
    d.rectangle((x, y, x + 18, y + 12), outline=TEXT, width=1)
    d.rectangle((x + 18, y + 3, x + 21, y + 9), fill=TEXT)
    w = max(1, int(16 * pct / 100.0))
    d.rectangle((x + 1, y + 1, x + 1 + w, y + 11), fill=TEXT)


def _wifi(d, cx, cy, fill=TEXT):
    for r in (4, 8, 12):
        d.arc((cx - r, cy - r, cx + r, cy + r), 225, 315, fill=fill, width=2)
    d.ellipse((cx - 2, cy + 2, cx + 2, cy + 6), fill=fill)


def _filter_pad(d, x=104, y=7, fill=TEXT, dim=DIM):
    """#3 Digital Filter/HDR Capture/Pixel Shift Resolution：星标后的圆角竖片+方框+斜笔（m59；手册顶栏图元剪影近似）。

    只能确认剪影（约 26×18）；确切语义（画板/叠帧/滤镜笔）无法从 30–40px 扫描确认，按可见形状近似、不宣称语义。
    """
    d.rounded_rectangle((x, y, x + 10, y + 18), radius=3, outline=dim, width=1)  # 左圆角竖片
    d.rectangle((x + 9, y + 1, x + 26, y + 16), outline=fill, width=1)           # 方框
    d.line((x + 12, y + 14, x + 23, y + 4), fill=fill, width=2)                  # 斜笔
    d.polygon([(x + 10, y + 15), (x + 17, y + 13), (x + 14, y + 8)], fill=fill)  # 笔尖


def _drive_badge(d, fill=DIM, ink=TEXT):
    """#21 Drive Mode：右簇顶部横卧盾形徽章 + 内框（m59；手册 印刷 p.10 图近似，x341..379 / y163..184）。"""
    d.line([(360, 163), (379, 168), (375, 181), (360, 184), (345, 181), (341, 168), (360, 163)],
           fill=fill, width=1, joint="curve")
    d.rectangle((351, 168, 369, 178), outline=ink, width=1)


def _custom_image_icon(d, ink=TEXT, bg=None):
    """#24 Custom Image：右簇右侧小照片（白框+镜头+山形）+ 8 辐色轮（m59；近似，x402..446×y188..223）。"""
    import math
    bg = BG if bg is None else bg
    d.rounded_rectangle((402, 188, 436, 214), radius=2, fill=ink)
    d.ellipse((407, 193, 420, 206), fill=bg)
    d.ellipse((411, 197, 416, 202), fill=ink)
    d.polygon([(402, 212), (412, 203), (422, 212)], fill=bg)
    cx, cy, r = 437, 214, 9
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=bg, outline=ink, width=1)
    for ang in (0, 45, 90, 135):
        a = math.radians(ang)
        dx, dy = r * math.cos(a), r * math.sin(a)
        d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=ink, width=1)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=bg)


def _evcomp_icon(d, ink=TEXT, dim=DIM):
    """#11 EV Compensation/Exposure Bracketing：EV 框左上 (250,39)-(266,55) 对角分割方框：上左 +、下右 −；无数值。"""
    d.rectangle((250, 39, 266, 55), outline=ink, width=1)
    d.line((250, 55, 266, 39), fill=dim, width=1)                    # 对角分半
    d.line((253, 44, 259, 44), fill=ink, width=1)                    # 上左 +
    d.line((256, 41, 256, 47), fill=ink, width=1)
    d.line((259, 51, 265, 51), fill=ink, width=1)                    # 下右 −


def render_status(width=W, height=H, values=None):
    """画 K-3 II Status Screen 的宿主近似复刻（手册 印刷 p.10 / PDF p.12 画面）。返回 PIL.Image。

    m53 打磨：顶栏右侧按手册顺序 Wi-Fi → GPS/LOG → SR ON → 电池；去掉顶部弧线、改在 ISO 行左侧画
    e-dial 弧线；EV 条刻度标签按手册 -5 4 3 2 1 ▲ 1 2 3 4 +5（无 0）；+1.0 前补闪光曝光补偿小图标；
    2000 前补卡/存储图标。
    m59（按 `m59_status_icons_design.md` 原型坐标）：补 #3（星标后圆角竖片+方框+斜笔 `_filter_pad`，x104..130/y7..25）、
    #21（右簇顶部盾形徽章+内框 `_drive_badge`，x341..379/y163..184）、#24（右簇右侧照片+8 辐色轮
    `_custom_image_icon`，x402..446/y188..223）；SPOT anchor 186→192 给徽章让位；#11 改对角分割方框 ± `_evcomp_icon`。
    `STATUS_LIST_ONLY = ()`（26/26 均有近似呈现）；#14/#23 不换位（页图编号引线与可见 SPOT 文字矛盾，按可见内容归属）。
    """
    # v23.0：16 项宿主默认也从 PARAM_SPECS 填入（ex 只多出未改的默认键；默认画面字节不变）
    ex = dict(STANDBY_EXAMPLE)
    ex.update({k: PARAM_SPECS[k]["default"] for k in PARAM_SPECS})
    if values:
        ex.update(values)
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    # --- 顶栏：曝光模式 / USER 模式 / 星标 / [Wi-Fi → GPS/LOG → SR ON → 电池]（m53 按手册顺序）
    _mode = str(ex.get("exposure_mode", "P"))
    if len(_mode) <= 1:
        _text(d, (8, 0), _mode, 30)                 # 默认 P：与 v22 同一调用（字节不变）
    else:
        _text(d, (8, 4), _mode, 18)                 # Sv/Tv/Av/TAv 等多字符模式缩字号
    _text(d, (40, 5), "USER1", 9, DIM)
    _text(d, (40, 17), "HYPER", 9, DIM)
    _sparkle(d, 86, 18, 7)
    _filter_pad(d, 104, 7)                      # m59 #3 Digital Filter/HDR/Pixel Shift 图元（剪影近似）
    _wifi(d, 360, 15)
    _text(d, (380, 2), "GPS", 8, DIM)
    _text(d, (380, 12), "LOG", 8, DIM)
    _text(d, (414, 2), "SR", 8, DIM)
    _text(d, (414, 12), "ON", 8, DIM)
    _battery(d, 452, 8)
    # --- 左列：快门 / 光圈
    _box(d, (10, 36, 234, 96))
    _dial(d, 32, 66, 12)
    _text(d, (228, 42), ex["shutter"], 36, TEXT, anchor="ra")
    _box(d, (10, 102, 234, 162))
    _dial(d, 32, 132, 12)
    _text(d, (228, 108), ex["aperture"], 36, TEXT, anchor="ra")
    # --- 右列：EV 条 / ISO
    _box(d, (246, 36, 470, 96))
    _evcomp_icon(d)                             # m59 #11 EV 补偿：框内 ± 斜分（原为裸 ± 文本）
    for i in range(11):
        x = 274 + i * 17
        h = 12 if i == 5 else (9 if i % 5 == 0 else (7 if i % 2 == 0 else 4))
        d.line((x, 62 - h, x, 62), fill=TEXT, width=1)
    # 0 位的三角指示（手册画面上指针在中央）
    d.polygon([(274 + 5 * 17, 64), (274 + 5 * 17 - 5, 54), (274 + 5 * 17 + 5, 54)], fill=TEXT)
    # m53：刻度标签按手册 -5 4 3 2 1 ▲ 1 2 3 4 +5（无 0 字样）
    _text(d, (274, 66), "-5", 7, DIM, anchor="ma")
    for i, lab in ((1, "4"), (2, "3"), (3, "2"), (4, "1"),
                   (6, "1"), (7, "2"), (8, "3"), (9, "4")):
        _text(d, (274 + i * 17, 66), lab, 7, DIM, anchor="ma")
    _text(d, (274 + 10 * 17, 66), "+5", 7, DIM, anchor="ma")
    _box(d, (246, 102, 470, 162))
    # m53：e-dial 弧线移到 ISO 行（m47 §3.4：手册在 ISO 行左侧也有弧线）
    _dial(d, 256, 136, 9)
    _text(d, (270, 108), "ISO", 13)
    _text(d, (270, 128), ex["iso_auto"], 9, DIM)
    _text(d, (468, 108), ex["iso"], 36, TEXT, anchor="ra")
    # --- 中左：AF 点框 + 对焦方式（AF.S）
    _box(d, (30, 172, 108, 232), fill=(20, 20, 20))
    d.rectangle((54, 188, 84, 214), outline=TEXT, width=1)
    d.rectangle((66, 198, 72, 204), fill=TEXT)
    _box(d, (114, 172, 202, 232), fill=(20, 20, 20))
    _text(d, (158, 199), ex["focus"], 17, TEXT, anchor="mm")
    # --- 中右：右簇（#21 徽章在上 / #22 AWB 左 / #14 SPOT 文本 / #24 右 / #25 下）
    # 页图编号引线称 #14 在左框、#23 在中央，但图内中央明明写着 SPOT（AE Metering 示例值）——按可见内容
    # 不换位（SPOT 在右簇上、AF 靶框在左框）；这是读图归属近似，不是手册标注的严格复刻。
    _drive_badge(d)                                             # m59 #21 Drive Mode（盾形徽章+内框 y163..184）
    _text(d, (360, 192), ex["metering"], 16, TEXT, anchor="mm")   # #14 AE Metering（SPOT）
    _text(d, (300, 216), ex["wb"], 14, DIM, anchor="mm")          # #22 AWB
    _custom_image_icon(d)                                       # m59 #24 Custom Image（照片+8 辐色轮 x402..446）
    d.polygon([(360, 224), (372, 240), (364, 240), (369, 256), (350, 236), (359, 236)], fill=TEXT)  # #25 闪光
    # --- 底部：文件格式 / 张数 / 存储容量
    d.polygon([(14, 250), (14, 262), (24, 256)], fill=TEXT)
    _text(d, (28, 246), "1", 10, DIM)
    _text(d, (40, 244), "RAW", 15)
    _text(d, (86, 244), ex["raw"], 16)
    # m53：#19 闪光曝光补偿（+1.0 前的小 ± 图标；手册画在 RAW 行右侧）
    d.rounded_rectangle((190, 246, 208, 258), radius=2, outline=DIM, width=1)
    _text(d, (199, 252), "±", 8, DIM, anchor="mm")
    _text(d, (214, 246), ex["ev"], 15)
    d.polygon([(14, 278), (14, 290), (24, 284)], fill=TEXT)
    _text(d, (28, 274), "2", 10, DIM)
    _text(d, (40, 272), "JPEG", 15)
    _text(d, (88, 272), ex["jpeg"], 16)
    _text(d, (214, 274), ex["wb_fine"], 12, DIM)
    # m53：手册底部右侧是 卡/存储图标 + 2000（m48 已删掉多余的右下第二只电池）
    d.rounded_rectangle((394, 286, 414, 302), radius=2, outline=TEXT, width=1)
    d.line((398, 293, 410, 293), fill=TEXT, width=1)
    _text(d, (470, 300), ex["capacity"], 22, TEXT, anchor="ra")
    _note = _host_note_text(ex)
    if _note:
        _draw_host_note(d, _note, width)
    return im


def wrap_label(name, width=23):
    """把字段名折成 <= width 个字符的多行（优先按空格折，超长词硬折）；不改字。

    m52：旧 4×7 索引格用它在 114×37 的格内显示**完整**手册字段名（m73 起 render_panel 改用 A 模式版式，不再调用；函数保留）。
    """
    lines = []
    cur = ""
    for word in str(name).split(" "):
        cand = word if not cur else cur + " " + word
        if len(cand) <= width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            while len(word) > width:
                lines.append(word[:width])
                word = word[width:]
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---- m73：Control Panel A 模式（手册 印刷 p.12 / PDF p.14 左上“A mode”画面）--------
# 只做 A 模式：24/28 个字段（1–22,27,28；23–26 属 C 模式，A 画面没有）。5 列×3 行 + header + 宽值行 + 底行。
# 坐标是本机为 480×320 重排的近似（扫描约 30–40px 级）；图标均自绘近似，不是像素级复刻。
PANEL_A_IDS = tuple(range(1, 23)) + (27, 28)                  # 24
PANEL_A_OMITTED_IDS = (23, 24, 25, 26)                       # C 模式 only
PANEL_A_SELECTED_ID = 5                                       # ISO AUTO Setting（值行高亮）
PANEL_A_FIELD_RECTS = {
    1: (14, 6, 310, 30), 2: (14, 30, 310, 56), 3: (332, 6, 370, 56),
    4: (372, 6, 469, 56), 5: (10, 64, 284, 106), 6: (289, 64, 377, 106),
    7: (382, 64, 470, 106), 8: (10, 110, 98, 158), 9: (103, 110, 191, 158),
    10: (196, 110, 284, 158), 11: (289, 110, 377, 158), 12: (382, 110, 470, 158),
    13: (10, 162, 98, 210), 14: (103, 162, 191, 210), 15: (196, 162, 284, 210),
    16: (289, 162, 377, 210), 17: (382, 162, 470, 210), 18: (10, 214, 98, 262),
    19: (103, 214, 191, 262), 20: (196, 214, 284, 262), 21: (289, 214, 377, 262),
    22: (382, 214, 470, 262), 27: (10, 266, 377, 304), 28: (382, 266, 470, 304),
}

# m76：另两套 Control Panel（手册 p.14）；A 屏 render_panel()/PANEL_A_* 保持不动。
PANEL_LV_IDS = PANEL_A_IDS                       # 24/28：同 A（1–22,27,28；23–26 未画）
PANEL_LV_OMITTED_IDS = PANEL_A_OMITTED_IDS
PANEL_LV_SELECTED_ID = 5                         # ISO AUTO Setting 值行高亮（同 A）
PANEL_LV_FIELD_RECTS = PANEL_A_FIELD_RECTS       # 与 A 同布局，仅 #16/#17 内容不同
PANEL_C_IDS = (1, 2, 3, 4, 6, 7, 8, 9, 15, 16, 17, 18, 20, 21, 23, 24, 25, 26, 27, 28)  # 20/28
PANEL_C_OMITTED_IDS = (5, 10, 11, 12, 13, 14, 19, 22)      # 不在 C 画面
PANEL_C_SELECTED_ID = 23                         # 推断：C 图首格曝光设置高亮（p.14 页图亮框）
PANEL_C_FIELD_RECTS = {
    1: (14, 6, 310, 30), 2: (14, 30, 310, 56), 3: (332, 6, 370, 56), 4: (372, 6, 469, 56),
    23: (10, 64, 98, 112), 6: (103, 64, 191, 112), 7: (196, 64, 284, 112),
    8: (289, 64, 377, 112), 9: (382, 64, 470, 112),
    16: (10, 116, 98, 164), 17: (103, 116, 191, 164), 15: (196, 116, 284, 164),
    24: (289, 116, 377, 164), 25: (382, 116, 470, 164),
    18: (10, 168, 98, 216), 20: (103, 168, 191, 216), 26: (196, 168, 284, 216),
    21: (289, 168, 377, 216),
    27: (10, 266, 377, 304), 28: (382, 266, 470, 304),
}


def render_panel(width=W, height=H, variant="A", values=None):
    """画 K-3 II Control Panel 的 **A 模式（A mode）**宿主近似复刻（m73；手册 印刷 p.12/PDF p.14 左上屏）。

    只画 A 模式的 24/28 个字段（1–22,27,28）；23–26 属 C 模式（不画）——不宣称 28/28 在屏。
    #5 ISO AUTO Setting 为选中高亮（TEXT 2px 边 + (40,40,40) 底）；#1/#2 是文本行不是高亮。
    坐标按 480×320 重排（页图扫描很小），图标为自绘近似；非像素级、非固件像素。
    m76：`variant="LV"` 时只把 #16/#17 换成 Live View 面板内容（其余 22 格与 A 逐字节相同）；
    默认 `"A"` 的调用/像素/文字调用序列完全不变。
    v27.0：`values` 仅含 changed 的 host 参数（focus/format/filter/exposure_mode）时覆盖对应格；
    v31.0：另 A/LV #20 的 jpeg_pixels（文本）/jpeg_quality（文字代替星）按 changed 覆盖。
    默认 None/{} 走原手册示例（逐字节不变）。
    """
    vals = dict(values) if values else {}
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    # 所有字段格：EDGE 1px + PANEL 底；#5 例外（选中高亮）
    for i, r in PANEL_A_FIELD_RECTS.items():
        if i == PANEL_A_SELECTED_ID:
            _box(d, r, radius=4, fill=(40, 40, 40), outline=TEXT, width=2)
        else:
            _box(d, r, radius=4, fill=PANEL, outline=EDGE)
    # 1/2：Function name / Setting（文本行；非高亮）
    _text(d, (16, 8), "ISO AUTO Setting", 19)
    _text(d, (16, 31), "Adjustment Range", 19)
    # 3：卡槽 1/2 + ▶（三角语义未知，只照剪影）
    d.polygon([(332, 17), (344, 21), (332, 25)], fill=TEXT)
    for yy, lab in ((8, "1"), (32, "2")):
        d.rounded_rectangle((346, yy, 368, yy + 20), radius=2, outline=TEXT, width=1)
        _text(d, (357, yy + 10), lab, 11, TEXT, anchor="mm")
    # 4：可拍张数 ×2（12345）
    _text(d, (466, 8), "12345", 16, TEXT, anchor="ra")
    _text(d, (466, 32), "12345", 16, TEXT, anchor="ra")
    # 5：ISO AUTO Setting（选中高亮；100-3200）
    _text(d, (18, 68), "ISO", 7, DIM)
    _text(d, (18, 80), "AUTO", 7, DIM)
    _text(d, (60, 85), "100-3200", 27, TEXT, anchor="lm")
    d.line([(264, 82), (270, 90), (276, 82)], fill=TEXT, width=2)
    # 6：Highlight Correction（菱形 + AUTO）
    d.line([(304, 74), (316, 85), (304, 96), (292, 85), (304, 74)], fill=DIM, width=1)
    _text(d, (331, 84), "AUTO", 11, TEXT, anchor="lm")
    # 7：Shadow Correction（圆拱 + AUTO）
    d.arc((391, 74, 415, 104), 180, 360, fill=DIM, width=1)
    d.line((391, 104, 415, 104), fill=DIM, width=1)
    _text(d, (423, 84), "AUTO", 11, TEXT, anchor="lm")
    # 8：Digital Filter（同心圆 + OFF）
    d.ellipse((16, 124, 34, 142), outline=DIM, width=1)
    d.ellipse((21, 129, 29, 137), outline=DIM, width=1)
    _text(d, (41, 134), "OFF", 12, TEXT, anchor="lm")
    # 9：HDR Capture（HDR / OFF 两行）
    _text(d, (147, 118), "HDR", 9, DIM, anchor="ma")
    _hdr = str(vals.get("filter", "OFF"))
    if _hdr.startswith("HDR "):
        _hdr = _hdr[4:]
    _text(d, (147, 131), _hdr, 12, TEXT, anchor="ma")
    # 10：Pixel Shift Resolution（3×3 方块 + OFF）
    for gy in range(3):
        for gx in range(3):
            d.rectangle((203 + gx * 6, 124 + gy * 6, 206 + gx * 6, 127 + gy * 6), fill=DIM)
    _text(d, (228, 134), "OFF", 12, TEXT, anchor="lm")
    # 11：High-ISO NR（ISONR / AUTO）
    _text(d, (333, 118), "ISONR", 9, DIM, anchor="ma")
    _text(d, (333, 131), "AUTO", 9, TEXT, anchor="ma")
    # 12：Slow Shutter Speed NR（小钟 + NR / AUTO）
    d.ellipse((391, 123, 409, 141), outline=DIM, width=1)
    d.line((400, 126, 400, 132), fill=DIM, width=1)
    d.line((400, 132, 405, 135), fill=DIM, width=1)
    _text(d, (412, 120), "NR", 9, DIM, anchor="lm")
    _text(d, (412, 135), "AUTO", 9, TEXT, anchor="lm")
    # 13：Distortion Correction（3×3 点阵 + OFF）
    for gy in range(3):
        for gx in range(3):
            d.point((18 + gx * 5, 180 + gy * 5), fill=DIM)
    _text(d, (41, 185), "OFF", 12, TEXT, anchor="lm")
    # 14：Peripheral Illumination Correction（方框 + OFF）
    d.rectangle((110, 178, 128, 196), outline=DIM, width=1)
    d.rectangle((114, 182, 124, 192), outline=DIM, width=1)
    _text(d, (133, 185), "OFF", 12, TEXT, anchor="lm")
    # 15：AF Assist Light（四芒星 + ON）
    _sparkle(d, 215, 184, 8, DIM)
    _text(d, (239, 185), "ON", 12, TEXT, anchor="lm")
    # 16/17：A 模式是 AF.S + 黑底靶框；LV 变体（m76）是人脸+取景角括 + PEAK/OFF 两行
    if variant == "LV":
        _panel_face_icon(d, 333, 186)
        _text(d, (426, 170), "PEAK", 9, DIM, anchor="ma")
        _text(d, (426, 183), "OFF", 12, TEXT, anchor="ma")
    else:
        _text(d, (302, 185), str(vals.get("focus", "AF.S")), 17, TEXT, anchor="lm")
        d.rounded_rectangle((394, 173, 446, 199), radius=4, fill=(8, 8, 8))
        d.rectangle((416, 182, 426, 192), fill=TEXT)
    # 18：Memory Card Options（→ + 1/2 徽标）
    d.line((15, 235, 28, 235), fill=DIM, width=1)
    d.polygon([(28, 231), (32, 235), (28, 239)], fill=DIM)
    for yy, lab in ((219, "1"), (240, "2")):
        d.rounded_rectangle((35, yy, 55, yy + 19), radius=2, outline=TEXT, width=1)
        _text(d, (45, yy + 10), lab, 10, TEXT, anchor="mm")
    # 19：File Format（JPEG；v27：format changed 时覆盖）
    _text(d, (112, 236), str(vals.get("format", "JPEG")), 17, TEXT, anchor="lm")
    # 20：JPEG Recorded Pixels / Quality（默认 L + 3 星；v31：changed 的 jpeg_pixels/jpeg_quality 覆盖）
    _px = vals.get("jpeg_pixels")
    _q = vals.get("jpeg_quality")
    if _px is not None and str(_px) != "L":
        _text(d, (205, 227), str(_px), 16, TEXT, anchor="lm")
    else:
        _text(d, (205, 227), "L", 26, TEXT, anchor="lm")
    if _q is not None and str(_q) != "BEST":
        _text(d, (236, 237), str(_q), 9, TEXT, anchor="lm")
    else:
        _sparkle(d, 236, 224, 6, TEXT)
        _sparkle(d, 236, 235, 6, TEXT)
        _sparkle(d, 236, 246, 6, TEXT)
    # 21：Shake Reduction/Movie SR（SR + ON；手形以文字近似）
    _text(d, (300, 236), "SR", 13, TEXT, anchor="lm")
    _text(d, (325, 237), "ON", 9, TEXT, anchor="lm")
    # 22：AA Filter Simulator（斜线阴影方框 + OFF）
    d.rectangle((391, 225, 414, 248), outline=DIM, width=1)
    for k in (4, 10, 16, 22):
        d.line((391, 225 + k, 391 + 23 - (k - 4), 248), fill=DIM, width=1)
    _text(d, (420, 237), "OFF", 12, TEXT, anchor="lm")
    # 27：Current date and time（手册示例）
    _text(d, (16, 279), "05/05/2015  10:30 AM", 20, TEXT, anchor="lm")
    # 28：Destination（A 图不可辨；借 C 模式箭头作推断占位）
    d.line((414, 285, 445, 285), fill=DIM, width=1)
    d.polygon([(445, 285), (436, 280), (436, 290)], fill=DIM)
    return im


def _panel_face_icon(d, cx, cy):
    """m76：Control Panel LV/C 的 #16「人脸 + 四角取景括」近似图标（手册 p.14 剪影，非像素级）。"""
    x0, y0, x1, y1 = cx - 27, cy - 16, cx + 27, cy + 16
    arm = 8
    for px, sx, py, sy in ((x0, 1, y0, 1), (x1, -1, y0, 1), (x0, 1, y1, -1), (x1, -1, y1, -1)):
        d.line((px, py, px + sx * arm, py), fill=DIM, width=1)
        d.line((px, py, px, py + sy * arm), fill=DIM, width=1)
    d.ellipse((cx - 12, cy - 11, cx + 12, cy + 13), outline=DIM, width=1)
    d.ellipse((cx - 6, cy - 4, cx - 4, cy - 2), fill=DIM)
    d.ellipse((cx + 4, cy - 4, cx + 6, cy - 2), fill=DIM)
    d.arc((cx - 7, cy - 1, cx + 7, cy + 11), 20, 160, fill=DIM, width=1)


def render_panel_lv(width=W, height=H, values=None):
    """画 Control Panel 的 **Live View 拍摄面板**（m76；24/28 字段；手册 印刷 p.12/PDF p.14 中图）。

    与 A 同 rect 布局（1–22,27,28；23–26 未画），#5 ISO AUTO Setting 仍高亮；仅 #16/#17 改内容：
    #16 由 "AF.S" 改人脸+取景角括图标（无文字）；#17 由黑底靶框改 PEAK/OFF 两行。图标为自绘近似。
    v27.0：`values` 仅 changed 时覆盖 #19 format / #9 filter（#16 为人脸图标不显示 focus 文字）。
    """
    return render_panel(width, height, variant="LV", values=values)   # 只有 #16/#17 分支不同；A 默认路径不动


def render_panel_c(width=W, height=H, values=None):
    """画 Control Panel 的 **C 模式面板**（m76；20/28 字段；手册 印刷 p.12/PDF p.14 下图）。

    只画 1,2,3,4,6,7,8,9,15,16,17,18,20,21,23,24,25,26,27,28；不画 5,10–14,19,22。
    无宽值行（3 行×5 列；第 3 行第 5 列空，无框）；#23 Exposure Setting 首格选中高亮（页图亮框推断）。
    图标为自绘近似；数值为手册示例；非像素级、非固件像素。
    v27.0：`values` 仅 changed 时覆盖 #2/#23 exposure_mode（模式名/模式字母）与 #9 filter（HDR）。
    默认 None/{} 逐字节不变。
    """
    vals = dict(values) if values else {}
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    for i, r in PANEL_C_FIELD_RECTS.items():
        if i == PANEL_C_SELECTED_ID:
            _box(d, r, radius=4, fill=(40, 40, 40), outline=TEXT, width=2)
        else:
            _box(d, r, radius=4, fill=PANEL, outline=EDGE)
    # 1/2：Exposure Setting / 模式名（默认 P=Program AE；v27：exposure_mode changed 时覆盖模式名）；3：卡槽 1/2 + ▶；4：可拍/可录时间 1:23'45" ×2
    _c_mode = str(vals.get("exposure_mode", "P"))
    _c_program = PANEL_C_MODE_PROGRAM.get(_c_mode, "Program AE")
    _text(d, (16, 8), "Exposure Setting", 19)
    _text(d, (16, 31), _c_program, 19 if _c_program == "Program AE" else 13)
    d.polygon([(332, 17), (344, 21), (332, 25)], fill=TEXT)
    for yy, lab in ((8, "1"), (32, "2")):
        d.rounded_rectangle((346, yy, 368, yy + 20), radius=2, outline=TEXT, width=1)
        _text(d, (357, yy + 10), lab, 11, TEXT, anchor="mm")
    _text(d, (466, 8), "1:23'45\"", 16, TEXT, anchor="ra")
    _text(d, (466, 32), "1:23'45\"", 16, TEXT, anchor="ra")
    # 23：Exposure Setting —— P + 摄影机图标（双圆盘+机身）+ ∨；首格选中高亮（推断）
    d.ellipse((25, 78, 34, 87), outline=DIM, width=1)
    d.ellipse((35, 78, 44, 87), outline=DIM, width=1)
    d.rounded_rectangle((24, 89, 48, 104), radius=2, outline=DIM, width=1)
    d.ellipse((33, 93, 39, 99), outline=DIM, width=1)
    _text(d, (56, 88), _c_mode, 22 if len(_c_mode) <= 2 else 17, TEXT, anchor="lm")
    d.line([(82, 88), (86, 94), (90, 88)], fill=TEXT, width=2)
    # 6：Highlight Correction（菱形 + AUTO）
    d.line([(118, 77), (130, 88), (118, 99), (106, 88), (118, 77)], fill=DIM, width=1)
    _text(d, (145, 88), "AUTO", 11, TEXT, anchor="lm")
    # 7：Shadow Correction（圆拱 + AUTO）
    d.arc((205, 76, 229, 106), 180, 360, fill=DIM, width=1)
    d.line((205, 106, 229, 106), fill=DIM, width=1)
    _text(d, (237, 88), "AUTO", 11, TEXT, anchor="lm")
    # 8：Digital Filter（同心圆 + OFF）
    d.ellipse((295, 79, 313, 97), outline=DIM, width=1)
    d.ellipse((300, 84, 308, 92), outline=DIM, width=1)
    _text(d, (319, 88), "OFF", 12, TEXT, anchor="lm")
    # 9：HDR Capture（HDR / OFF 两行；v27：filter changed 时覆盖）
    _c_hdr = str(vals.get("filter", "OFF"))
    if _c_hdr.startswith("HDR "):
        _c_hdr = _c_hdr[4:]
    _text(d, (426, 77), "HDR", 9, DIM, anchor="ma")
    _text(d, (426, 90), _c_hdr, 12, TEXT, anchor="ma")
    # 16：AF Mode/Contrast AF —— 人脸 + 四角取景括（无文字）
    _panel_face_icon(d, 54, 140)
    # 17：Focusing area / Focus Peaking（PEAK / OFF 两行）
    _text(d, (147, 128), "PEAK", 9, DIM, anchor="ma")
    _text(d, (147, 141), "OFF", 12, TEXT, anchor="ma")
    # 15：AF Assist Light（四芒星 + ON）
    _sparkle(d, 215, 140, 8, DIM)
    _text(d, (239, 140), "ON", 12, TEXT, anchor="lm")
    # 24：Recording Sound Level（麦克风 + 10）；25：Playback Sound Volume（耳机 + 10）
    d.rounded_rectangle((303, 128, 311, 141), radius=4, outline=DIM, width=1)
    d.arc((299, 136, 315, 150), 0, 180, fill=DIM, width=1)
    d.line((307, 150, 307, 154), fill=DIM, width=1)
    d.line((300, 155, 314, 155), fill=DIM, width=1)
    _text(d, (326, 140), "10", 17, TEXT, anchor="lm")
    d.arc((395, 129, 421, 155), 180, 360, fill=DIM, width=1)
    d.rounded_rectangle((395, 146, 403, 156), radius=2, outline=DIM, width=1)
    d.rounded_rectangle((413, 146, 421, 156), radius=2, outline=DIM, width=1)
    _text(d, (430, 140), "10", 17, TEXT, anchor="lm")
    # 18：Memory Card Options（→ + 仅 1 枚徽标；C 图无 [2]）
    d.line((15, 190, 28, 190), fill=DIM, width=1)
    d.polygon([(28, 186), (32, 190), (28, 194)], fill=DIM)
    d.rounded_rectangle((35, 174, 55, 193), radius=2, outline=TEXT, width=1)
    _text(d, (45, 183), "1", 10, TEXT, anchor="mm")
    # 20：JPEG Recorded Pixels...（FHD 圆角细框）；26：Framerate（30p）；21：SR ON
    d.rounded_rectangle((114, 181, 172, 201), radius=2, outline=TEXT, width=1)
    _text(d, (143, 191), "FHD", 17, TEXT, anchor="mm")
    _text(d, (206, 192), "30p", 17, TEXT, anchor="lm")
    _text(d, (300, 190), "SR", 13, TEXT, anchor="lm")
    _text(d, (325, 191), "ON", 9, TEXT, anchor="lm")
    # 27：date/time；28：Destination 飞机图标（C 图可见）
    _text(d, (16, 279), "05/05/2015  10:30 AM", 20, TEXT, anchor="lm")
    d.line((410, 286, 444, 286), fill=DIM, width=2)
    d.polygon([(412, 286), (416, 278), (421, 286)], fill=DIM)
    d.polygon([(427, 286), (432, 278), (437, 278), (434, 286)], fill=DIM)
    d.polygon([(427, 286), (432, 294), (437, 294), (434, 286)], fill=DIM)
    return im


def render_info_select(width=W, height=H, values=None):
    """画 Shooting Info Display selection screen（取景器 4 选项版）的宿主示意复刻。

    手册 印刷 p.13（PDF p.15）文字表 + 印刷 p.10（PDF p.12）缩略图：底层仍是状态屏画面，
    居中的深色圆角浮层里有标题（示例选中 "Status Screen"）与 4 个横排图标。
    仅做**显示**：C/D 选择、E 确认未实现；图标/位置是近似（缩略图很小，非像素级复刻）。
    """
    base = render_status(width, height, values=values).convert("RGBA")
    dim = Image.new("RGBA", base.size, (0, 0, 0, 150))
    im = Image.alpha_composite(base, dim).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((56, 84, 424, 242), radius=12, fill=(18, 18, 18),
                        outline=(120, 120, 120), width=1)
    _text(d, (width // 2, 110), INFO_SELECT_VIEWFINDER[0], 18, TEXT, anchor="mm")
    xs = [125, 205, 285, 365]
    cy = 165
    # 选中项（第 1 项）底衬（近似高亮；手册缩略图第 1 个图标为高亮）
    d.rounded_rectangle((xs[0] - 22, cy - 22, xs[0] + 22, cy + 22), radius=5, fill=(52, 52, 52))
    # 1) Status Screen：列表/网格图标
    d.rounded_rectangle((xs[0] - 14, cy - 14, xs[0] + 14, cy + 14), radius=3, outline=TEXT, width=2)
    for dy in (-6, 0, 6):
        d.line((xs[0] - 8, cy + dy, xs[0] + 8, cy + dy), fill=TEXT, width=2)
    # 2) Electronic Level：圆 + 横线
    d.ellipse((xs[1] - 15, cy - 15, xs[1] + 15, cy + 15), outline=TEXT, width=2)
    d.line((xs[1] - 10, cy, xs[1] + 10, cy), fill=TEXT, width=2)
    # 3) Display Off：屏框 + 斜杠
    d.rectangle((xs[2] - 15, cy - 12, xs[2] + 15, cy + 12), outline=TEXT, width=2)
    d.line((xs[2] - 13, cy + 11, xs[2] + 13, cy - 11), fill=TEXT, width=2)
    # 4) Electronic Compass：圆 + 指针
    d.ellipse((xs[3] - 15, cy - 15, xs[3] + 15, cy + 15), outline=TEXT, width=2)
    d.polygon([(xs[3], cy - 10), (xs[3] + 4, cy), (xs[3], cy + 10), (xs[3] - 4, cy)], fill=TEXT)
    for x, label in zip(xs, INFO_SELECT_VIEWFINDER):
        _text(d, (x, 201), label, 7, DIM, anchor="mm")
    _text(d, (width // 2, 226),
          "host drawn · manual print p.13 (PDF p.15) · display only (C/D/E not implemented)",
          7, DIM, anchor="mm")
    return im


def render_liveview(width=W, height=H, values=None):
    """画 Live View（Standard Information Display）的宿主示意复刻（手册 印刷 p.11 / PDF p.13）。

    **背景是占位示意**：模拟器没有相机输入/成像链路，直接读取不到取景画面；这里只画带
    "LIVE VIEW placeholder" 字样的渐变占位，并叠 26 字段/手册示例值的近似 HUD（位置/图标近似）。
    """
    ex = LIVEVIEW_EXAMPLE if not values else {**LIVEVIEW_EXAMPLE, **values}
    im = Image.new("RGB", (width, height), (18, 22, 26))
    d = ImageDraw.Draw(im)
    # 1) 取景画面占位：竖向渐变 + 斜向光带 + 居中字样
    for y in range(height):
        t = y / float(max(1, height - 1))
        d.line((0, y, width - 1, y),
               fill=(int(18 + 18 * t), int(24 + 14 * t), int(30 + 10 * t)))
    d.polygon([(0, 230), (width, 60), (width, 140), (0, 310)], fill=(30, 40, 46))
    _text(d, (width // 2, 150), "LIVE VIEW", 34, (70, 78, 86), anchor="mm")
    _text(d, (width // 2, 182), "placeholder (host drawn · no camera image)", 9, (96, 102, 108),
          anchor="mm")
    # 2) 顶部 HUD（1–11 的图形/值近似）
    d.rectangle((0, 0, width, 32), fill=(14, 16, 18))
    _lv_mode = str(ex.get("exposure_mode", "P"))
    if len(_lv_mode) <= 1:
        _text(d, (8, 3), _lv_mode, 24, TEXT)       # 默认 P：同一调用
    else:
        _text(d, (8, 7), _lv_mode, 16, TEXT)
    d.polygon([(44, 6), (36, 18), (42, 18), (38, 28), (50, 14), (44, 14)], fill=TEXT)   # Flash
    d.rectangle((58, 9, 74, 25), outline=TEXT, width=1)                                   # Drive
    d.rectangle((61, 6, 77, 22), outline=TEXT, width=1)
    _lv_wb = str(ex.get("wb", "AWB"))
    _lv_wb = LIVEVIEW_WB_SHORT.get(_lv_wb, _lv_wb)    # 长白平衡值缩成 LV 顶栏能放下的短值
    _text(d, (86, 8), _lv_wb, 12)
    _sparkle(d, 122, 16, 7)                                                               # Custom Image
    _text(d, (136, 9), ex["filter"], 11, DIM)
    _wifi(d, 202, 16)
    _text(d, (218, 8), "GPS", 10)
    d.ellipse((250, 8, 270, 28), outline=TEXT, width=1)                                   # AE Metering
    d.ellipse((258, 16, 262, 20), fill=TEXT)
    _text(d, (280, 8), "SR", 10)
    _battery(d, 452, 6)
    # 3) 左侧温度警告（12）
    d.polygon([(8, 40), (14, 40), (11, 46)], fill=ORANGE)
    d.line((10, 48, 10, 64), fill=ORANGE, width=2)
    _text(d, (6, 68), "TEMP", 7, DIM)
    # 4) 右上水平电子水平仪（13）；右缘垂直（14）
    d.line((330, 44, 468, 44), fill=DIM, width=1)
    d.line((399, 40, 399, 48), fill=TEXT, width=2)
    d.line((474, 80, 474, 250), fill=DIM, width=1)   # m56：右移 6px，避免穿 +1.7EV 字形
    d.line((470, 165, 478, 165), fill=TEXT, width=2)
    # 5) 左下直方图（15）—— 放在底部状态行上方（避免被底部条盖住）
    d.rectangle((8, 214, 86, 268), outline=EDGE)
    hs = [6, 10, 14, 22, 28, 36, 30, 42, 34, 26, 20, 14, 9, 6]
    bw = 72 // len(hs)
    for i, hv in enumerate(hs):
        x = 12 + i * bw
        d.rectangle((x, 265 - hv, x + bw - 1, 265), fill=DIM)
    _text(d, (8, 202), "HISTOGRAM", 6, DIM)
    # 6) 右中 EV 补偿（16）+ EV 条（17）
    _text(d, (470, 84), ex["ev"], 15, TEXT, anchor="ra")
    for i in range(9):
        x = 398 + i * 8
        h = 8 if i == 4 else 5
        d.line((x, 112, x, 112 + h), fill=DIM, width=1)
    d.polygon([(430, 118), (426, 112), (434, 112)], fill=TEXT)
    # 7) 中央人脸检测框（26）
    for (x0, y0, dx, dy) in ((170, 108, 1, 1), (310, 108, -1, 1),
                              (170, 192, 1, -1), (310, 192, -1, -1)):
        d.line((x0, y0, x0 + 16 * dx, y0), fill=TEXT, width=2)
        d.line((x0, y0, x0, y0 + 16 * dy), fill=TEXT, width=2)
    _text(d, (240, 100), "Face Detection", 8, DIM, anchor="mm")
    # 8) 底部状态行 19–25（+18 操作引导 ±0EV）
    d.rectangle((0, 270, width, 310), fill=(12, 14, 16))
    _text(d, (96, 280), "AE-L", 10, DIM)
    _text(d, (128, 277), ex["shutter"], 16, TEXT)
    _text(d, (190, 277), ex["aperture"], 16, TEXT)
    _lv_iso = str(ex.get("iso", "1600"))
    _text(d, (238, 277), _lv_iso, 16, TEXT)
    # v23：5 位 ISO（12800/25600）比默认 1600 宽，会把 ISO AUTO 压住 → 按实宽右移（默认仍 280，字节不变）
    if _lv_iso == "1600":
        _lv_auto_x = 280
    else:
        try:
            _lv_auto_x = max(280, 238 + int(d.textlength(_lv_iso, font=_font(16))) + 4)
        except Exception:
            _lv_auto_x = 290
    _text(d, (_lv_auto_x, 280), ex["iso_auto"], 7, DIM)
    _lv_fmt = str(ex.get("format", "RAW"))
    if _lv_fmt == "RAW":
        _text(d, (320, 278), _lv_fmt, 13, TEXT)   # 默认：同一调用
    else:
        _text(d, (320, 281), _lv_fmt, 10, TEXT)   # JPEG / RAW+ 稍窄，避免压到卡槽框 (x=350)
    d.rounded_rectangle((350, 279, 364, 297), radius=2, outline=TEXT, width=1)
    _text(d, (357, 288), "1", 9, TEXT, anchor="mm")
    _text(d, (372, 279), ex["capacity"], 14, TEXT)
    _text(d, (470, 283), ex["ev_bar"], 10, DIM, anchor="ra")
    _text(d, (width // 2, 314),
          "host drawn · manual print p.11 (PDF p.13) · example values · live image is a placeholder",
          6, DIM, anchor="mm")
    return im


def _photo_placeholder(d, box=(0, 0, W, H)):
    """Playback 回放画面占位：宿主渐变+斜带+文字；不是已拍图像/不是相机输入/不是手册照片。"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i in range(10):
        t = i / 9.0
        col = (int(22 + 20 * t), int(32 + 26 * t), int(42 + 32 * t))
        d.rectangle((x0, y0 + i * h // 10, x1, y0 + (i + 1) * h // 10), fill=col)
    if w >= 300 and h >= 200:
        d.polygon([(x0 + int(w * 0.16), y1), (x0 + int(w * 0.50), y0),
                   (x0 + int(w * 0.70), y0), (x0 + int(w * 0.36), y1)], fill=(50, 66, 78))
        d.polygon([(x0 + int(w * 0.55), y1), (x0 + int(w * 0.88), y0),
                   (x0 + int(w * 0.95), y0), (x0 + int(w * 0.62), y1)], fill=(38, 52, 64))
        _text(d, ((x0 + x1) // 2, (y0 + y1) // 2 - 8), "PLAYBACK IMAGE", 22, (150, 172, 186), anchor="mm")
        _text(d, ((x0 + x1) // 2, (y0 + y1) // 2 + 14), "placeholder (host drawn · no captured image)", 10,
              (120, 142, 156), anchor="mm")
    elif w >= 100:
        _text(d, ((x0 + x1) // 2, (y0 + y1) // 2 - 3), "PLAYBACK", 11, (150, 172, 186), anchor="mm")
        _text(d, ((x0 + x1) // 2, (y0 + y1) // 2 + 9), "placeholder", 8, (120, 142, 156), anchor="mm")
    d.rectangle(box, outline=(52, 68, 80))


def _pb_flash_icon(d, x, y, fill=TEXT):
    """小闪电（Playback 底条 +0.3 前的闪光补偿示意；近似）。"""
    d.polygon([(x + 6, y), (x + 12, y + 8), (x + 7, y + 8), (x + 11, y + 17),
               (x, y + 7), (x + 5, y + 7)], fill=fill)


def _pb_footer(d, text):
    """底部小字（6px；过长时自动缩到 5/4px，保证居中不越 480 边）。"""
    size = 6
    while size > 4 and d.textlength(text, font=_font(size)) > 474:
        size -= 1
    _text(d, (W // 2, 312), text, size, DIM, anchor="mm")


def _pb_top_hist(d):
    """Histogram 顶带（#2 RGB 切换徽标 / #3 protect / #4 卡槽 / #5 文件号 / #6 AEL RAW 徽标）。"""
    d.rectangle((0, 0, W, 30), fill=(14, 18, 22))
    _text(d, (8, 8), "AEL RAW", 10, TEXT)                       # #6 Save RAW Data（页图 AEL RAW 徽标）
    d.rounded_rectangle((244, 8, 274, 22), radius=2, outline=TEXT, width=1)
    _text(d, (259, 15), "RGB", 8, TEXT, anchor="mm")            # #2 切换指示
    d.polygon([(283, 8), (287, 13), (279, 13)], fill=TEXT)      # ▲ 上
    d.polygon([(283, 22), (287, 17), (279, 17)], fill=DIM)      # ▼ 下
    d.rectangle((299, 13, 309, 21), outline=TEXT, width=1)      # #3 protect：小锁（近似）
    d.arc((301, 8, 307, 17), 180, 360, fill=TEXT, width=1)
    d.rounded_rectangle((318, 9, 327, 21), radius=2, outline=TEXT, width=1)   # #4 卡槽 1
    d.line((321, 12, 324, 12), fill=TEXT, width=1)
    _text(d, (332, 15), "1", 8, DIM, anchor="mm")
    _text(d, (474, 8), PB_HIST_EXAMPLE["file"], 13, TEXT, anchor="ra")   # #5 文件号


def _pb_bottom_bar(d, ex, flash=True):
    """Playback 底条（#7 File Format / 8 快门 / 9 光圈 / 10 感光度 / 11 EV 补偿 + 闪光图标）。"""
    d.rectangle((0, 270, W, 300), fill=(14, 18, 22))
    _text(d, (8, 278), ex["format"], 13, TEXT)
    _text(d, (56, 276), ex["shutter"], 16, TEXT)
    _text(d, (134, 276), ex["aperture"], 16, TEXT)
    _text(d, (198, 278), ex["iso"], 13, TEXT)
    if flash:
        _pb_flash_icon(d, 382, 281)
    _text(d, (474, 278), ex["ev"], 14, TEXT, anchor="ra")


def render_pb_standard(width=W, height=H):
    """Playback Mode - Standard Information Display（m60；手册 印刷 p.14 / PDF p.16 页图的宿主近似示意）。"""
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    _photo_placeholder(d, (0, 0, width, height))
    _text(d, (350, 6), PB_STD_EXAMPLE["frame"], 12, DIM)                       # 帧 1
    _text(d, (474, 6), PB_STD_EXAMPLE["file"], 14, TEXT, anchor="ra")         # 100-0001
    d.rounded_rectangle((386, 27, 414, 41), radius=2, outline=TEXT, width=1)  # AEL 徽标（近似）
    _text(d, (400, 34), PB_STD_EXAMPLE["badge1"], 8, TEXT, anchor="mm")
    d.rounded_rectangle((418, 27, 446, 41), radius=2, outline=TEXT, width=1)  # RAW 徽标
    _text(d, (432, 34), PB_STD_EXAMPLE["badge2"], 8, TEXT, anchor="mm")
    _pb_bottom_bar(d, PB_STD_EXAMPLE)
    _pb_footer(d, "host drawn · manual print p.14 (PDF p.16) · example values · playback image is a placeholder")
    return im


def render_pb_none(width=W, height=H):
    """Playback Mode - No Information Display（m60；只显示回放画面占位；手册 印刷 p.14/PDF p.16 文字表）。"""
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    _photo_placeholder(d, (0, 0, width, height))
    _pb_footer(d, "host drawn · manual print p.14 (PDF p.16) · No Information Display · playback image is a placeholder")
    return im


def _pb_mode_icon(d, i, cx, cy, col):
    """selection 浮层里 5 个模式图标（近似；不是手册像素级）。"""
    if i == 0:   # Standard: 照片 + 底条
        d.rectangle((cx - 18, cy - 14, cx + 18, cy + 6), fill=(36, 48, 58), outline=col)
        d.line((cx - 10, cy + 9, cx + 10, cy + 9), fill=col, width=2)
        d.line((cx - 6, cy + 6, cx - 2, cy + 12), fill=col, width=1)
    elif i == 1:  # Detailed: 缩略图 + 两栏文字线
        d.rectangle((cx - 20, cy - 14, cx - 8, cy + 14), fill=(36, 48, 58), outline=col)
        for j, yy in enumerate((-10, -4, 2, 8)):
            d.line((cx - 3, yy, cx + 8, yy), fill=col, width=1)
            d.line((cx + 11, yy, cx + 18, yy), fill=col, width=1 if j % 2 else 2)
        d.line((cx + 9, cy - 12, cx + 9, cy + 12), fill=col, width=1)
    elif i == 2:  # Histogram: 山形直方图
        pts = [(cx - 18, cy + 12), (cx - 14, cy + 2), (cx - 9, cy + 6), (cx - 4, cy - 8),
               (cx + 1, cy + 4), (cx + 6, cy - 3), (cx + 11, cy + 7), (cx + 16, cy + 2), (cx + 18, cy + 12)]
        d.polygon(pts, fill=col)
        d.line((cx - 18, cy + 13, cx + 18, cy + 13), fill=col, width=1)
    elif i == 3:  # RGB Histogram: 2×2（左图/右三柱/下两栏）
        d.rectangle((cx - 18, cy - 13, cx - 4, cy - 1), fill=(36, 48, 58), outline=col)
        for k, hh in enumerate((6, 11, 8)):
            d.line((cx + 2 + k * 5, cy - 1, cx + 2 + k * 5, cy - 1 - hh), fill=col, width=3)
        for k, hh in enumerate((10, 6, 9, 5)):
            d.line((cx - 16 + k * 5, cy + 13, cx - 16 + k * 5, cy + 13 - hh), fill=col, width=3)
        for k, hh in enumerate((8, 11, 6)):
            d.line((cx + 3 + k * 5, cy + 13, cx + 3 + k * 5, cy + 13 - hh), fill=col, width=3)
    else:  # No Information: 纯照片
        d.rectangle((cx - 17, cy - 13, cx + 17, cy + 13), fill=(36, 48, 58), outline=col)
        d.ellipse((cx - 12, cy - 8, cx - 5, cy - 1), outline=col, width=1)
        d.line((cx - 14, cy + 10, cx - 4, cy + 1), fill=col, width=1)
        d.line((cx - 4, cy + 10, cx + 4, cy + 3), fill=col, width=1)


def render_pb_select(selected=0, width=W, height=H):
    """Playback Info Display selection 浮层（m60；手册 印刷 p.14 / PDF p.16 页图近似）。

    底仍是 Standard 回放画面；居中深灰盒（白边 2px）+ 标题=当前高亮模式名 + 5 个图标横排；第 1 个默认高亮。
    C/D 选择、E 确认用 4WL/4WR/4WOK 的宿主演示（不是真机按键）。
    """
    base = render_pb_standard(width, height).convert("RGB")
    im = Image.blend(base, Image.new("RGB", base.size, (0, 0, 0)), 0.45)
    d = ImageDraw.Draw(im)
    selected = int(selected) % len(PB_DISPLAY_MODES)
    d.rounded_rectangle((36, 92, 444, 218), radius=4, fill=(22, 22, 22), outline=TEXT, width=2)
    _text(d, (240, 112), PB_DISPLAY_MODES[selected], 18, TEXT, anchor="mm")
    for i, x in enumerate((64, 138, 212, 286, 360)):
        sel = (i == selected)
        d.rounded_rectangle((x, 128, x + 56, 172), radius=4,
                            fill=(46, 46, 46) if sel else (30, 30, 30),
                            outline=TEXT if sel else (110, 110, 110), width=3 if sel else 1)
        _pb_mode_icon(d, i, x + 28, 150, TEXT if sel else DIM)
    _text(d, (240, 198), "LEFT / RIGHT: select   ·   OK: confirm   (host demo)", 7, DIM, anchor="mm")
    _pb_footer(d, "host drawn · manual print p.14 (PDF p.16) · 5 display modes · playback image is a placeholder · example values")
    return im


_PB_HIST_BARS_BRIGHT = (10, 16, 20, 15, 22, 30, 46, 62, 55, 38, 30, 42, 60, 78, 88, 64, 45, 32, 24, 18, 10, 6)
_PB_HIST_RGB = {
    "R": (8, 12, 18, 26, 34, 28, 22, 18, 15, 20, 30, 42, 50, 44, 36, 28, 20, 14, 10, 6),
    "G": (6, 10, 14, 20, 30, 42, 38, 30, 24, 18, 22, 30, 40, 48, 40, 32, 24, 16, 10, 6),
    "B": (5, 9, 14, 20, 26, 34, 46, 52, 48, 40, 32, 26, 20, 14, 10, 8, 6, 4, 3, 2),
}


def render_pb_hist(kind="bright", width=W, height=H):
    """Playback Mode - Histogram Display（bright）或 RGB Histogram Display（rgb）（m60；手册 印刷 p.15/PDF p.17）。

    直方图为**示意柱**（非亮度测量）；R/G/B 颜色是宿主提示（手册为灰度图）；回放画面为占位。
    """
    if kind not in ("bright", "rgb"):
        raise ValueError("kind 必须是 'bright' 或 'rgb'")
    if kind == "bright":
        im = Image.new("RGB", (width, height), (16, 22, 28))
        d = ImageDraw.Draw(im)
        _photo_placeholder(d, (0, 0, width, height))
        _pb_top_hist(d)
        _pb_bottom_bar(d, PB_HIST_EXAMPLE)
        d.rectangle((96, 136, 402, 266), fill=(20, 20, 20), outline=(70, 70, 70))
        for i, hv in enumerate(_PB_HIST_BARS_BRIGHT):
            x = 104 + i * 13
            d.rectangle((x, 262 - hv, x + 11, 262), fill=(228, 230, 232))
        _pb_footer(d, "host drawn · manual print p.15 (PDF p.17) · Histogram (Brightness) · bars illustrative, not measured · playback image is a placeholder · example values")
        return im
    im = Image.new("RGB", (width, height), (16, 18, 20))
    d = ImageDraw.Draw(im)
    _pb_top_hist(d)
    _pb_bottom_bar(d, PB_HIST_EXAMPLE)
    _photo_placeholder(d, (8, 38, 232, 144))
    d.rectangle((8, 150, 232, 266), fill=(20, 20, 20), outline=(70, 70, 70))
    for i, hv in enumerate(_PB_HIST_BARS_BRIGHT[:16]):
        x = 12 + i * 13
        d.rectangle((x, 262 - hv, x + 11, 262), fill=(228, 230, 232))
    for (lab, box, col) in (
            ("R", (240, 38, 472, 108), (224, 120, 120)),
            ("G", (240, 114, 472, 184), (120, 205, 130)),
            ("B", (240, 190, 472, 266), (125, 155, 235))):
        x0, y0, x1, y1 = box
        d.rectangle(box, fill=(20, 20, 20), outline=(70, 70, 70))
        _text(d, (x0 + 7, y0 + 5), lab, 11, col)
        hs = _PB_HIST_RGB[lab]
        base = y1 - 4
        bw = 11
        for i, hv in enumerate(hs):
            x = x0 + 22 + i * (bw + 1)
            if x + bw - 2 > x1 - 6:
                break
            h2 = min(int(hv * (y1 - y0 - 14) / 55.0) + 2, y1 - y0 - 10)
            d.rectangle((x, base - h2, x + bw - 2, base), fill=col)
    _pb_footer(d, "host drawn · manual print p.15 (PDF p.17) · RGB Histogram Display · R/G/B colored bars = host hint, illustrative (not measured) · playback image is a placeholder · example values")
    return im


def _pb_rot_badge(d, x=9, y=9, ink=TEXT):
    """#2 Rotation information：缩略图左上角旋转角标（圆弧+箭头；近似）。"""
    d.arc((x, y, x + 15, y + 15), 30, 300, fill=ink, width=1)
    d.polygon([(x + 13, y + 1), (x + 16, y + 8), (x + 8, y + 7)], fill=ink)


def _pb_lock_icon(d, x, y, ink=TEXT):
    """#6 Protect setting：小锁（近似）。"""
    d.rectangle((x, y + 6, x + 11, y + 16), outline=ink, width=1)
    d.arc((x + 2, y, x + 9, y + 10), 180, 360, fill=ink, width=1)


def _pb_card_icon(d, x, y, ink=TEXT):
    """#7 Card slot number in use：小卡（近似）。"""
    d.rounded_rectangle((x, y, x + 11, y + 14), radius=2, outline=ink, width=1)
    d.line((x + 3, y + 3, x + 8, y + 3), fill=ink, width=1)


def _pb_drive_mini(d, x, y, ink=TEXT):
    """#9 Drive Mode 小徽章（近似）。"""
    d.line([(x + 11, y), (x + 21, y + 4), (x + 19, y + 13), (x + 11, y + 16),
            (x + 3, y + 13), (x + 1, y + 4), (x + 11, y)], fill=DIM, width=1)
    d.rectangle((x + 6, y + 4, x + 16, y + 11), outline=ink, width=1)


def _pb_meter_icon(d, x, y, ink=TEXT):
    """#19 AE Metering：圆+准星（近似）。"""
    d.rounded_rectangle((x, y, x + 20, y + 20), radius=3, outline=DIM, width=1)
    d.ellipse((x + 4, y + 4, x + 16, y + 16), outline=ink, width=1)
    d.line((x + 2, y + 10, x + 18, y + 10), fill=ink, width=1)
    d.line((x + 10, y + 2, x + 10, y + 18), fill=ink, width=1)


def _pb_stars(d, x, y, n=3, r=5, ink=TEXT):
    """#27 JPEG Quality：星形（自绘近似）。"""
    import math
    for k in range(n):
        cx = x + k * (2 * r + 3) + r
        pts = []
        for i in range(10):
            rr = r if i % 2 == 0 else r * 0.45
            a = math.radians(-90 + i * 36)
            pts.append((cx + rr * math.cos(a), y + r + rr * math.sin(a)))
        d.polygon(pts, fill=ink)
    return x + n * (2 * r + 3)


def _pb_feature_icon(d, i, x, y, ink=TEXT):
    """#29–35 七个校正功能小图标（自绘近似；i=0..6 → 29..35；不是手册像素）。"""
    d.rounded_rectangle((x, y, x + 24, y + 24), radius=2, fill=(20, 20, 20), outline=(70, 70, 70))
    cx, cy = x + 12, y + 12
    if i == 0:      # 29 Highlight Correction：半亮太阳
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=ink, width=1)
        d.pieslice((cx - 5, cy - 5, cx + 5, cy + 5), -90, 90, fill=ink)
    elif i == 1:    # 30 Shadow Correction：下半亮
        d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=ink, width=1)
        d.pieslice((cx - 5, cy - 5, cx + 5, cy + 5), 90, 270, fill=ink)
    elif i == 2:    # 31 Distortion Correction：弯线
        for k in (-5, 0, 5):
            d.arc((cx + k - 8, cy - 8, cx + k + 8, cy + 8), 200, 340, fill=ink, width=1)
    elif i == 3:    # 32 Peripheral Illumination Correction：圆+四角
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), outline=ink, width=1)
        for dx, dy in ((0, -8), (0, 8), (-8, 0), (8, 0)):
            d.line((cx + dx * 0.7, cy + dy * 0.7, cx + dx, cy + dy), fill=ink, width=1)
    elif i == 4:    # 33 Lateral Chromatic Aberration：两色错位圆
        d.ellipse((cx - 7, cy - 4, cx + 1, cy + 4), outline=(240, 140, 140), width=1)
        d.ellipse((cx - 1, cy - 4, cx + 7, cy + 4), outline=(130, 180, 250), width=1)
    elif i == 5:    # 34 Diffraction Correction：点+环
        d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=ink)
        d.arc((cx - 7, cy - 7, cx + 7, cy + 7), 0, 360, fill=ink, width=1)
    else:           # 35 Color Fringe Correction：RGB 三点
        d.ellipse((cx - 7, cy - 2, cx - 1, cy + 4), fill=(240, 120, 120))
        d.ellipse((cx - 2, cy - 2, cx + 4, cy + 4), fill=(120, 220, 130))
        d.ellipse((cx + 2, cy - 2, cx + 8, cy + 4), fill=(130, 170, 250))


def _pb_param_icon(d, i, x, y, ink=DIM):
    """#37 Custom Image parameters 的 7 行小图标（自绘近似）。"""
    cx, cy = x + 9, y + 9
    if i == 0:
        d.polygon([(cx, cy - 7), (cx + 2, cy - 2), (cx + 7, cy - 2), (cx + 3, cy + 2),
                   (cx + 4, cy + 7), (cx, cy + 4), (cx - 4, cy + 7), (cx - 3, cy + 2),
                   (cx - 7, cy - 2), (cx - 2, cy - 2)], outline=ink)
    elif i == 1:
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), outline=ink, width=1)
        d.line((cx - 6, cy, cx + 6, cy), fill=ink, width=1)
    elif i == 2:
        d.rectangle((cx - 6, cy - 6, cx + 6, cy + 6), outline=ink, width=1)
        d.rectangle((cx - 3, cy - 3, cx + 3, cy + 3), outline=ink, width=1)
    elif i == 3:
        d.polygon([(cx, cy - 7), (cx + 7, cy + 6), (cx - 7, cy + 6)], outline=ink)
    elif i == 4:
        d.polygon([(cx, cy - 7), (cx + 7, cy), (cx, cy + 7), (cx - 7, cy)], outline=ink)
    elif i == 5:
        d.arc((cx - 6, cy - 6, cx + 6, cy + 6), 30, 300, fill=ink, width=2)
    else:
        d.line((cx - 7, cy, cx + 7, cy), fill=ink, width=1)
        d.line((cx, cy - 7, cx, cy + 7), fill=ink, width=1)


def _pb_person_icon(d, x, y, ink=TEXT):
    """#49 Photographer 的人物图标（近似）。"""
    d.ellipse((x + 5, y + 1, x + 14, y + 10), outline=ink, width=1)
    d.arc((x, y + 10, x + 19, y + 28), 180, 360, fill=ink, width=1)


def _pb_warn_icon(d, x, y, ink=TEXT):
    """#48 Tampered image warning 的警示三角（近似）。"""
    d.polygon([(x + 10, y), (x + 20, y + 17), (x, y + 17)], outline=ink)
    d.line((x + 10, y + 5, x + 10, y + 11), fill=ink, width=2)
    d.rectangle((x + 9, y + 13, x + 11, y + 15), fill=ink)


def _pb_clock_icon(d, x, y, ink=TEXT):
    """#47 UTC（Universal Coordinated Time）的时钟图标（近似）。"""
    d.ellipse((x, y, x + 18, y + 18), outline=ink, width=1)
    d.line((x + 9, y + 4, x + 9, y + 9), fill=ink, width=1)
    d.line((x + 9, y + 9, x + 13, y + 11), fill=ink, width=1)
    _text(d, (x - 1, y + 18), "UTC", 5, DIM)


def _pb_globe_icon(d, x, y, ink=TEXT):
    """#45 Latitude / #46 Longitude 的地球图标（近似）。"""
    d.ellipse((x, y, x + 16, y + 16), outline=ink, width=1)
    d.line((x + 8, y, x + 8, y + 16), fill=ink, width=1)
    d.line((x, y + 8, x + 16, y + 8), fill=ink, width=1)
    d.arc((x + 3, y, x + 13, y + 16), 0, 360, fill=ink, width=1)


def _pb_alt_icon(d, x, y, ink=TEXT):
    """#43 Altitude 的山形图标（近似）。"""
    d.line([(x, y + 16), (x + 8, y + 2), (x + 12, y + 9), (x + 16, y + 5), (x + 22, y + 16)], fill=ink, width=1)


def _pb_compass_icon(d, x, y, ink=TEXT):
    """#44 Lens direction 的罗盘图标（近似）。"""
    d.ellipse((x, y, x + 18, y + 18), outline=ink, width=1)
    d.line((x + 5, y + 13, x + 13, y + 5), fill=ink, width=1)
    d.polygon([(x + 3, y + 15), (x + 7, y + 11), (x + 7, y + 15)], fill=ink)


def _pb_ci_setting_icon(d, x=398, y=14, ink=TEXT):
    """#36 Custom Image setting：小框+星+圆+线（自绘近似）。"""
    d.rounded_rectangle((x, y, x + 34, y + 24), radius=2, outline=ink, width=1)
    _pb_stars(d, x + 3, y + 5, 1, 6, ink)
    d.ellipse((x + 21, y + 5, x + 29, y + 13), outline=ink, width=1)
    d.line((x + 20, y + 17, x + 29, y + 17), fill=ink, width=1)


def render_pb_detail(part=1, width=W, height=H):
    """Detailed Information Display · Still（m61；手册 印刷 p.14–15 / PDF p.16–17 页图近似）。

    part=1：Still 第 1 页（字段 1–38，38 项）；part=2：Page 2（新字段 43–50 = 8 项，回显 1,2,3,5,6,7,8）。
    图标为自绘近似；数值是手册示例；回放照片为占位；不是像素级/不是固件像素；Movies 28 项见 render_pb_detail_movie()（m62）。
    """
    if part not in (1, 2):
        raise ValueError("part 必须是 1 或 2")
    ex = DETAILED_STILL_EXAMPLE
    im = Image.new("RGB", (width, height), (17, 19, 22))
    d = ImageDraw.Draw(im)
    # 缩略图（#1）+ 旋转角标（#2）
    _photo_placeholder(d, (6, 6, 112, 88))
    _pb_rot_badge(d, 9, 9)
    # 顶带：#3 P+SHIFT，共享图标 #5 Wi-Fi / #6 protect / #7 卡槽 / #8 文件号（#4 只在 p1）
    _text(d, (116, 4), ex["mode"], 26, TEXT)
    _text(d, (140, 26), ex["shift"], 7, DIM)
    if part == 1:
        _filter_pad(d, 154, 8)                       # #4 Digital Filter（剪影）
    _wifi(d, 194, 18)
    _pb_lock_icon(d, 210, 10)
    _pb_card_icon(d, 232, 11)
    _text(d, (376, 8), ex["file"], 13, TEXT, anchor="ra")
    if part == 1:
        # 行2：#9 drive / #10 flash / #11 flash EC(+1.0) / #12 color moiré
        _pb_drive_mini(d, 116, 50)
        _pb_flash_icon(d, 144, 52)
        d.rectangle((168, 56, 184, 70), outline=DIM, width=1)
        _text(d, (176, 63), "±", 8, TEXT, anchor="mm")
        _text(d, (190, 54), ex["flash_ec"], 16, TEXT)
        d.rectangle((350, 52, 376, 74), outline=EDGE, width=1)
        for k in range(3):
            d.arc((352, 53 + k * 5, 374, 63 + k * 5), 190, 350, fill=TEXT, width=1)
        # 主区行1：#13 shutter / #14 aperture / #15 SR / #18 AF.S / #20 AF frame
        _text(d, (8, 96), ex["shutter"], 24, TEXT)
        _text(d, (104, 96), ex["aperture"], 24, TEXT)
        d.rounded_rectangle((168, 100, 202, 122), radius=2, outline=TEXT, width=1)
        _text(d, (185, 111), "SR", 9, TEXT, anchor="mm")
        _text(d, (208, 102), ex["focus"], 17, TEXT)
        d.rectangle((268, 96, 378, 158), fill=(18, 18, 18), outline=EDGE)
        d.rectangle((319, 123, 325, 129), fill=(72, 72, 72))
        # 主区行2：#16 ISO 1600 / #17 EV +1.5 / #19 metering + SPOT
        _text(d, (8, 140), "ISO", 10, DIM)
        _text(d, (34, 132), ex["iso"], 24, TEXT)
        d.rectangle((104, 138, 122, 156), outline=TEXT, width=1)
        d.line((106, 154, 120, 140), fill=DIM, width=1)
        d.line((108, 143, 114, 143), fill=TEXT, width=1)
        d.line((111, 140, 111, 146), fill=TEXT, width=1)
        _text(d, (126, 134), ex["ev"], 20, TEXT)
        _pb_meter_icon(d, 204, 136)
        _text(d, (230, 138), ex["metering"], 14, TEXT)
        # 行3：#21 5000K / #22 WB G1A1 / #23 HDR AUTO / #24 55.0mm
        _text(d, (8, 172), ex["wb"], 17, TEXT)
        _text(d, (94, 172), "WB", 9, DIM)
        _text(d, (112, 168), ex["wb_fine"], 18, TEXT)
        _text(d, (198, 172), "HDR", 13, TEXT)
        _text(d, (230, 176), "AUTO", 9, DIM)
        _text(d, (378, 170), ex["focal"], 18, TEXT, anchor="ra")
        # 行4：#25 JPEG / #26 24M / #27 stars / #29–35 七个图标
        _text(d, (8, 212), ex["format"], 16, TEXT)
        d.rounded_rectangle((62, 212, 102, 236), radius=2, outline=TEXT, width=1)
        _text(d, (82, 224), ex["pixels"], 12, TEXT, anchor="mm")
        _pb_stars(d, 112, 214, 3, 5.5)
        for k in range(7):
            _pb_feature_icon(d, k, 168 + k * 30, 212)
        # 底行：#28 sRGB / #38 date + time
        _text(d, (8, 264), ex["color_space"], 14, DIM)
        _text(d, (64, 262), ex["date"] + "   " + ex["time"], 16, TEXT)
        # 分隔线 + 右栏 #36 / #37（7 行 ±0）
        d.line((6, 160, 380, 160), fill=(60, 60, 60), width=1)
        d.line((6, 208, 380, 208), fill=(60, 60, 60), width=1)
        d.line((380, 4, 380, 306), fill=(60, 60, 60), width=1)
        d.line((382, 60, 476, 60), fill=(60, 60, 60), width=1)
        _pb_ci_setting_icon(d, 398, 14)
        for i in range(7):
            yy = 68 + i * 34
            _pb_param_icon(d, i, 390, yy + 2)
            _text(d, (470, yy), "±0", 12, DIM, anchor="ra")
    else:
        # Page 2：#43 altitude / #44 lens direction / #45 latitude / #46 longitude（右半）
        _pb_alt_icon(d, 214, 40)
        _text(d, (242, 36), ex["altitude"], 18, TEXT)
        _pb_compass_icon(d, 306, 38)
        _text(d, (330, 36), ex["direction"], 18, TEXT)
        _pb_globe_icon(d, 214, 62)
        _text(d, (378, 60), ex["latitude"], 15, TEXT, anchor="ra")
        _pb_globe_icon(d, 214, 79)
        _text(d, (378, 77), ex["longitude"], 15, TEXT, anchor="ra")
        # #47 UTC date/time（左两行）
        _pb_clock_icon(d, 8, 96)
        _text(d, (34, 96), ex["utc_date"], 17, TEXT)
        _pb_clock_icon(d, 8, 116)
        _text(d, (34, 116), ex["utc_time"], 17, TEXT)
        # #49 Photographer + #48 warning
        _pb_person_icon(d, 8, 142)
        _text(d, (36, 142), ex["photographer"], 16, TEXT)
        _pb_warn_icon(d, 8, 168)
        _text(d, (36, 168), ex["warning"], 13, TEXT)
        # #50 Copyright Holder + #48 warning
        d.ellipse((8, 200, 26, 218), outline=TEXT, width=1)
        _text(d, (17, 209), "C", 10, TEXT, anchor="mm")
        _text(d, (36, 198), ex["photographer"], 16, TEXT)
        _pb_warn_icon(d, 8, 226)
        _text(d, (36, 226), ex["warning"], 13, TEXT)
        d.line((8, 134, 470, 134), fill=(60, 60, 60), width=1)
        d.line((8, 192, 470, 192), fill=(60, 60, 60), width=1)
        d.line((8, 252, 470, 252), fill=(60, 60, 60), width=1)
    # 底部 ▼
    d.polygon([(240, 300), (234, 292), (246, 292)], fill=DIM)
    note = "Still p1 (1–38)" if part == 1 else "Still Page 2 (43–50 + echoes 1,2,3,5,6,7,8)"
    _pb_footer(d, "host drawn · manual print p.14–15 (PDF p.16–17) · Detailed Information Display — %s · example values · playback image is a placeholder" % note)
    return im


def _pb_movie_camera_icon(d, x=116, y=10, ink=TEXT):
    """#3 Exposure Mode 的 Movies 变体：小电影摄影机（双片盘+机身；自绘近似）。"""
    d.rounded_rectangle((x + 3, y + 9, x + 29, y + 24), radius=3, outline=ink, width=1)
    d.ellipse((x + 6, y + 1, x + 15, y + 10), outline=ink, width=1)
    d.ellipse((x + 16, y + 1, x + 25, y + 10), outline=ink, width=1)
    d.polygon([(x + 29, y + 13), (x + 35, y + 9), (x + 35, y + 22), (x + 29, y + 18)], outline=ink)


def _pb_mic_icon(d, x, y, ink=TEXT):
    """#40 Recording Sound Level 的麦克风图标（近似）。"""
    d.rounded_rectangle((x + 5, y, x + 13, y + 12), radius=3, outline=ink, width=1)
    d.arc((x + 2, y + 4, x + 16, y + 18), 0, 180, fill=ink, width=1)
    d.line((x + 9, y + 18, x + 9, y + 22), fill=ink, width=1)
    d.line((x + 5, y + 22, x + 13, y + 22), fill=ink, width=1)


def render_pb_detail_movie(width=W, height=H):
    """Detailed Information Display · Movies（m62；手册 印刷 p.14–15 / PDF p.16–17 的 Movies 页近似）。

    28 项 = STILL p1 的 24 项（无 #2/#10/#11/#12/#18/#20/#23/#27/#28/#30–34）+ 39–42（时长/录音电平/声音/帧率）。
    图标自绘近似；数值为手册示例；回放照片为占位；不是固件像素。
    """
    ex = DETAILED_MOVIE_EXAMPLE
    im = Image.new("RGB", (width, height), (17, 19, 22))
    d = ImageDraw.Draw(im)
    # #1 thumbnail（Movies 无 #2 rotation）
    _photo_placeholder(d, (6, 6, 112, 88))
    # 顶带：#3 movie camera / #4 filter / #5 Wi-Fi / #6 lock / #7 card / #8 100-0001
    _pb_movie_camera_icon(d, 116, 10)
    _filter_pad(d, 154, 8)
    _wifi(d, 194, 18)
    _pb_lock_icon(d, 210, 10)
    _pb_card_icon(d, 232, 11)
    _text(d, (376, 8), ex["file"], 13, TEXT, anchor="ra")
    # 行2：#9 drive（小）+ #39 duration 10'10"
    _pb_drive_mini(d, 116, 50)
    _text(d, (378, 44), ex["duration"], 24, TEXT, anchor="ra")
    # 主区行1：#13 shutter / #14 aperture / #15 SR / #40 mic+AUTO / #41 L R
    _text(d, (8, 96), ex["shutter"], 24, TEXT)
    _text(d, (104, 96), ex["aperture"], 24, TEXT)
    d.rounded_rectangle((168, 100, 202, 122), radius=2, outline=TEXT, width=1)
    _text(d, (185, 111), "SR", 9, TEXT, anchor="mm")
    _pb_mic_icon(d, 210, 98)
    _text(d, (234, 106), ex["audio_auto"], 11, DIM)
    d.ellipse((300, 100, 320, 122), outline=TEXT, width=1)
    _text(d, (310, 111), ex["sound_l"], 10, TEXT, anchor="mm")
    d.ellipse((326, 100, 346, 122), outline=TEXT, width=1)
    _text(d, (336, 111), ex["sound_r"], 10, TEXT, anchor="mm")
    # 主区行2：#16 ISO 1600 / #17 EV 0.0 / #19 metering（Movies 无 SPOT 文本）
    _text(d, (8, 140), "ISO", 10, DIM)
    _text(d, (34, 132), ex["iso"], 24, TEXT)
    d.rectangle((104, 138, 122, 156), outline=TEXT, width=1)
    d.line((106, 154, 120, 140), fill=DIM, width=1)
    d.line((108, 143, 114, 143), fill=TEXT, width=1)
    d.line((111, 140, 111, 146), fill=TEXT, width=1)
    _text(d, (126, 134), ex["ev"], 20, TEXT)
    _pb_meter_icon(d, 204, 136)
    # 行3：#21 5000K / #22 WB G1A1 / #24 55.0mm
    _text(d, (8, 172), ex["wb"], 17, TEXT)
    _text(d, (94, 172), "WB", 9, DIM)
    _text(d, (112, 168), ex["wb_fine"], 18, TEXT)
    _text(d, (378, 170), ex["focal"], 18, TEXT, anchor="ra")
    # 行4：#25 Movie / #26 FHD / #42 30p / #29 #35 两个 AUTO 图标
    _text(d, (8, 212), ex["format"], 16, TEXT)
    d.rounded_rectangle((70, 212, 110, 236), radius=2, outline=TEXT, width=1)
    _text(d, (90, 224), ex["pixels"], 12, TEXT, anchor="mm")
    _text(d, (118, 212), ex["framerate"], 15, TEXT)
    for k, x0 in enumerate((166, 214)):
        d.rounded_rectangle((x0, 212, x0 + 40, 236), radius=2, outline=(120, 120, 120), width=1)
        if k == 0:
            d.arc((x0 + 4, 216, x0 + 14, 226), 30, 300, fill=TEXT, width=1)
        else:
            d.rectangle((x0 + 5, 218, x0 + 13, 226), outline=TEXT, width=1)
            d.line((x0 + 9, 218, x0 + 9, 226), fill=TEXT, width=1)
        _text(d, (x0 + 23, 224), ex["audio_auto"], 8, TEXT, anchor="mm")
    # 底行：#38 date/time（Movies 无 #28 sRGB）
    _text(d, (64, 262), ex["date"] + "   " + ex["time"], 16, TEXT)
    # 分隔线 + 右栏 #36 / #37（7 行 ±0）
    d.line((6, 160, 380, 160), fill=(60, 60, 60), width=1)
    d.line((6, 208, 380, 208), fill=(60, 60, 60), width=1)
    d.line((380, 4, 380, 306), fill=(60, 60, 60), width=1)
    d.line((382, 60, 476, 60), fill=(60, 60, 60), width=1)
    _pb_ci_setting_icon(d, 398, 14)
    for i in range(7):
        yy = 68 + i * 34
        _pb_param_icon(d, i, 390, yy + 2)
        _text(d, (470, yy), "±0", 12, DIM, anchor="ra")
    d.polygon([(240, 300), (234, 292), (246, 292)], fill=DIM)
    _pb_footer(d, "host drawn · manual print p.14–15 (PDF p.16–17) · Detailed Information Display — Movies (28 items; no 2,10,11,12,18,20,23,27,28,30–34) · example values · playback image is a placeholder")
    return im


def _menu_text_w(d, s, size):
    try:
        return d.textlength(str(s), font=_font(size))
    except Exception:
        return len(str(s)) * size * 0.6


def _menu_softkey(d, x, y, key, label, right=False, width=W):
    """宿主软键小徽章（MENU Exit / 4WOK OK）。right=True 时 x 为右边界。"""
    kw = int(_menu_text_w(d, key, 9)) + 14
    lw = int(_menu_text_w(d, label, 10)) + 2
    total = kw + 6 + lw
    if right:
        x = x - total
    d.rounded_rectangle((x, y, x + kw, y + 18), radius=4, fill=(228, 228, 228), outline=(245, 245, 245))
    _text(d, (x + kw // 2, y + 9), key, 9, (15, 15, 15), anchor="mm")
    _text(d, (x + kw + 6, y + 9), label, 10, TEXT, anchor="lm")
    return total


def _menu_cat_glyphs(d, x0=14, y=18, active=0):
    """顶部 5 个类别小图标（宿主近似；active=当前类别 glyph 下标 0..4 高亮）。"""
    for i in range(5):
        cx = x0 + i * 25
        col = ORANGE if i == active else DIM
        if i == 0:      # camera = Rec. Mode
            d.rounded_rectangle((cx - 8, y - 6, cx + 8, y + 6), radius=2, outline=col, width=2)
            d.ellipse((cx - 3, y - 3, cx + 3, y + 3), outline=col, width=2)
        elif i == 1:    # playback triangle
            d.polygon([(cx - 5, y - 6), (cx + 6, y), (cx - 5, y + 6)], fill=col)
        elif i == 2:    # movie strip
            d.rectangle((cx - 8, y - 6, cx + 8, y + 6), outline=col, width=2)
            d.line((cx - 3, y - 6, cx - 3, y + 6), fill=col, width=2)
            d.line((cx + 3, y - 6, cx + 3, y + 6), fill=col, width=2)
        elif i == 3:    # setup gear
            d.ellipse((cx - 7, y - 7, cx + 7, y + 7), outline=col, width=2)
            d.ellipse((cx - 2, y - 2, cx + 2, y + 2), outline=col, width=2)
            d.line((cx - 7, y, cx - 9, y), fill=col, width=2)
            d.line((cx + 7, y, cx + 9, y), fill=col, width=2)
            d.line((cx, y - 7, cx, y - 9), fill=col, width=2)
            d.line((cx, y + 7, cx, y + 9), fill=col, width=2)
        else:           # custom setting / tool
            d.rounded_rectangle((cx - 8, y - 5, cx + 8, y + 5), radius=2, outline=col, width=2)
            d.line((cx - 4, y, cx + 4, y), fill=col, width=2)


def _menu_fit_text(d, s, size, max_width):
    """宿主菜单行文本裁剪：放得下原样；否则 ASCII "..." 收尾（不遮到右列）。"""
    s = str(s)
    if max_width <= 0:
        return ""
    if _menu_text_w(d, s, size) <= max_width:
        return s
    while len(s) > 1 and _menu_text_w(d, s + "...", size) > max_width:
        s = s[:-1]
    return s.rstrip() + "..."


def _menu_window(n, sel, max_rows=7):
    """菜单窗口（纯函数）：返回 (start, shown)，保证选中项在显示窗口内；n<=max_rows 时从 0 全显。"""
    n, max_rows = int(n), int(max_rows)
    if n <= 0 or max_rows <= 0:
        raise ValueError("菜单窗口参数须为正: n=%r max_rows=%r" % (n, max_rows))
    if n <= max_rows:
        return 0, n
    sel = int(sel) % n
    start = max(0, min(sel - max_rows // 2, n - max_rows))
    return start, max_rows


def _menu_row(d, y, rowh, label, val, sel, width=W, label_size=14, val_size=13, arrow=False):
    """一行菜单（选中反显；左标签右值；可选 ▶ 提示可进下一层）。"""
    fill = (238, 238, 238) if sel else (31, 31, 31)
    d.rounded_rectangle((14, y, width - 15, y + rowh), radius=3, fill=fill,
                        outline=(238, 238, 238) if sel else (70, 70, 70))
    fg = (12, 12, 12) if sel else TEXT
    cy = y + rowh // 2
    left = 26
    right = width - (45 if arrow else 26)
    val_s = str(val)
    if val_s:
        max_val = max(24, int((right - left) * 0.47))
        val_s = _menu_fit_text(d, val_s, val_size, max_val)
        vw = _menu_text_w(d, val_s, val_size)
    else:
        vw = 0
    label_s = _menu_fit_text(d, label, label_size, right - left - (vw + 10 if val_s else 0))
    _text(d, (left, cy), label_s, label_size, fg, anchor="lm")
    if val_s:
        _text(d, (right, cy), val_s, val_size, fg, anchor="rm")
    if arrow:
        ax = width - 34
        d.polygon([(ax, cy - 5), (ax + 8, cy), (ax, cy + 5)], fill=fg)


def render_menu(layer=ROOT_LAYER, root_selected=0, sub_selected=0, root_values=None,
                sub_values=None, notice="", width=W, height=H, tab_code="A1",
                detail_item_id=None, detail_index=0):
    """v35.0（Phase B / Menu P2）：宿主演示菜单渲染（480×320 PIL；非固件像素）。

    layer="root"：当前页签的根条目（A1–A4/B1/C1/D1–D4/E1–E4）；4WL/4WR 在调用方切页签。
    layer="image_capture"：A1 Image Capture Settings 的 4 行可调子菜单（sub_values 必须 4 个值）；
    layer="detail"：任意含组子项的目录行只读子页（detail_item_id + detail_index；值=手册默认/示例）。
    root_values 仅按 id 覆盖 root 行显示值（A1 由 RealStatusSource 传 HostParams 当前值）；
    notice 非空时占提示行（全 ASCII）。越界下标取模；非法层/页签/缺失 detail 父项/子项数不符抛 ValueError。
    """
    if layer not in MENU_LAYERS:
        raise ValueError("未知菜单层 %r（可选 root / image_capture / detail）" % (layer,))
    if tab_code not in MENU_TABS:
        raise ValueError("未知菜单页签 %r" % (tab_code,))
    if layer == SUBMENU_LAYER and tab_code != "A1":
        raise ValueError("Image Capture Settings 子菜单只存在于 A1")
    if layer == DETAIL_LAYER:
        if not detail_item_id:
            raise ValueError("detail 层需要 detail_item_id")
        det_children = hostmenu_detail_children(tab_code, detail_item_id)
        if not det_children:
            raise ValueError("detail 父项不存在或无子项: %r @ %s" % (detail_item_id, tab_code))
        det_parent = next(it for it in MENU_TABS[tab_code]["items"] if it["id"] == detail_item_id)
    else:
        det_children = ()
        det_parent = None
    cat = hostmenu_category_for_tab(tab_code)
    cat_tabs = tuple(cat["tabs"])
    tab_pos = cat_tabs.index(tab_code)
    root_items = MENU_TABS[tab_code]["items"]
    root_sel = int(root_selected) % len(root_items)
    sub_sel = int(sub_selected) % len(SUBMENU_ITEMS)
    rv = hostmenu_tab_values(tab_code, None)
    if root_values is not None:
        rv.update(dict(root_values))
    if layer == SUBMENU_LAYER:
        sv = list(sub_values) if sub_values is not None else hostmenu_submenu_values(HostParams())
        if len(sv) != len(SUBMENU_ITEMS):
            raise ValueError("sub_values 需要 %d 项（对应 Image Capture Settings 的 4 行）" % len(SUBMENU_ITEMS))
    else:
        sv = []

    im = Image.new("RGB", (width, height), (19, 19, 19))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, width - 1, height - 1), outline=(96, 96, 96), width=1)
    d.rectangle((1, 1, width - 2, 35), fill=(37, 37, 37))
    d.line((1, 35, width - 2, 35), fill=(100, 100, 100), width=1)
    if layer == ROOT_LAYER:
        _menu_cat_glyphs(d, active=int(cat["glyph"]))
        for i in range(len(cat_tabs)):
            x = 136 + i * 29
            active = (i == tab_pos)
            d.rounded_rectangle((x, 8, x + 22, 28), radius=3,
                                fill=(232, 232, 232) if active else (22, 22, 22),
                                outline=(210, 210, 210) if active else (100, 100, 100))
            _text(d, (x + 11, 18), str(i + 1), 13, (15, 15, 15) if active else DIM, anchor="mm")
        hdr = cat["title"] if len(cat_tabs) == 1 else "%s %d/%d" % (cat["title"], tab_pos + 1, len(cat_tabs))
        _text(d, (width - 12, 18), hdr, 11, ORANGE, anchor="rm")
        n = len(root_items)
        max_rows = 7
        start, shown = _menu_window(n, root_sel, max_rows)
        if n <= 6:
            y0, rowh, gap, lsize, vsize = 45, 29, 3, 14, 13
        else:
            y0, rowh, gap, lsize, vsize = 43, 25, 2, 13, 12
        for pos in range(shown):
            i = start + pos
            item = root_items[i]
            y = y0 + pos * (rowh + gap)
            val = str(rv.get(item["id"], ""))
            arrow = bool(item.get("submenu") or item.get("children"))
            _menu_row(d, y, rowh, item["label"], val, i == root_sel, width=width,
                      label_size=lsize, val_size=vsize, arrow=arrow)
        hint = notice or "4WU/4WD: select  ·  4WL/4WR: tabs  ·  4WOK: open  ·  MENU: exit"
        if n > max_rows:
            hint = notice or "rows %d-%d/%d  ·  4WU/4WD select  ·  4WL/4WR tabs  ·  MENU exit" % (start + 1, start + shown, n)
    elif layer == SUBMENU_LAYER:
        _text(d, (16, 18), "Image Capture Settings", 17, TEXT, anchor="lm")
        _text(d, (width - 12, 18), "submenu", 10, ORANGE, anchor="rm")
        y0, rowh, gap = 52, 32, 6
        for i, item in enumerate(SUBMENU_ITEMS):
            y = y0 + i * (rowh + gap)
            _menu_row(d, y, rowh, item["label"], sv[i], i == sub_sel, width=width,
                      label_size=14, val_size=14, arrow=False)
        hint = notice or "4WL/4WR: change  ·  4WOK: OK  ·  MENU: Cancel"
    else:
        # 只读目录子页（最多 7 行窗口；当前目录最多 6 行）：值=手册默认/示例，不改任何设置。
        _text(d, (16, 18), _menu_fit_text(d, det_parent["label"], 16, width - 128), 16, TEXT, anchor="lm")
        _text(d, (width - 12, 18), "read-only", 10, ORANGE, anchor="rm")
        n = len(det_children)
        det_sel = int(detail_index) % n
        max_rows = 7
        start, shown = _menu_window(n, det_sel, max_rows)
        if n <= 4:
            y0, rowh, gap, lsize, vsize = 50, 30, 6, 14, 13
        elif n == 5:
            y0, rowh, gap, lsize, vsize = 48, 28, 4, 13, 12
        else:
            y0, rowh, gap, lsize, vsize = 46, 25, 3, 13, 12
        dvals = hostmenu_detail_values(tab_code, detail_item_id)
        for pos in range(shown):
            i = start + pos
            y = y0 + pos * (rowh + gap)
            _menu_row(d, y, rowh, det_children[i]["label"], dvals[i], i == det_sel, width=width,
                      label_size=lsize, val_size=vsize, arrow=False)
        hint = notice or "4WU/4WD: select  ·  read-only catalog (manual defaults)  ·  MENU: back"
        if n > max_rows:
            hint = notice or "rows %d-%d/%d  ·  read-only catalog  ·  MENU: back" % (start + 1, start + shown, n)
    d.line((14, 246, width - 15, 246), fill=(65, 65, 65), width=1)
    _text(d, (16, 258), hint, 10, ORANGE if notice else DIM, anchor="lm")
    d.rectangle((1, 272, width - 2, 294), fill=(37, 37, 37))
    d.line((1, 272, width - 2, 272), fill=(100, 100, 100), width=1)
    if layer == ROOT_LAYER:
        _menu_softkey(d, 14, 274, "MENU", "Exit", width=width)
    elif layer == SUBMENU_LAYER:
        _menu_softkey(d, 14, 274, "MENU", "Cancel", width=width)
        _menu_softkey(d, width - 14, 274, "4WOK", "OK", right=True, width=width)
    else:
        _menu_softkey(d, 14, 274, "MENU", "Back", width=width)
    _text(d, (16, 303), "host demo menu P2 · layout manual print p.19 (PDF p.21) · catalog print p.20-26 (PDF p.22-28)", 7, DIM, anchor="lm")
    _text(d, (16, 313), "not firmware pixels / not live camera settings · only Image Capture Settings has host edits", 7, DIM, anchor="lm")
    return im

class RealStatusSource:
    """屏幕源：手册近似复刻的 K-3 II 四屏 + Playback 组（m60）：
    DISP/KEY8F 三态循环 status/panel/select；LIVE 进出 liveview 回原页；PLAY 进出 Playback（回原页）。

    m49：第三态「Shooting Info Display selection」取景器 4 选项版，只显示（不做选择）。
    m50：Live View 页（占位画面 + 26 字段 HUD；LIVE 宿主演示键进出；不是真机 K 键）。
    m60：Playback 组（手册 印刷 p.14–15/PDF p.16–17）——PLAY 是**宿主演示键**（非真机 Playback(3)）；
      Playback 内 KEY8F 开/关 5 项 selection 浮层（宿主演示 INFO(G)；DISP↔INFO 未证实）；m62：Detailed 页内 KEY91
      切换 Still/Movies 示例（宿主；真机按媒体类型自动）——Still 两页 46 项 / Movies 28 项，并集 50；
      浮层内 4WL/4WR 移高亮、4WOK 确认（0 pb_std / 1 pb_detail / 2 pb_hist / 3 pb_hist_rgb / 4 pb_none）；
      非浮层 4WL/4WR 在 Histogram 页切 Brightness↔RGB、在 Detailed 页翻 Still p1↔Page 2（m61）；PLAY 再按退出回进入前页；Live View 在 Playback 内忽略。
      回放画面全部是占位；数值是手册示例；直方图是示意柱；不是固件像素/不是真机截图。
    m76：Control Panel 三变体 A/LV/C（A/LV 24/28、C 20/28）；只在 page=='panel' 时 4WL/4WR 循环（宿主演示，非真机切面板键），
      4WR 前进/4WL 后退 A→LV→C→A；离开 panel（DISP/LIVE/PLAY）复位 A；status/select/liveview 上 4WL/4WR 仍 False；
      Playback 内 4WL/4WR 语义不变。info 在 panel 页带 panel_variant / fields_drawn / fields_total / variant_key。
    cheap=True：只靠 PIL 画图，不碰机器；不读机内状态。
    """
    kind = "image"
    cheap = True
    caption = CAPTION
    PB_PAGES = ("pb_std", "pb_select", "pb_detail", "pb_hist", "pb_hist_rgb", "pb_none")
    CAPTIONS = {"status": CAPTION, "panel": CAPTION_PANEL, "select": CAPTION_SELECT,
                "liveview": CAPTION_LIVEVIEW,
                "pb_std": CAPTION_PB_STD, "pb_select": CAPTION_PB_SELECT,
                "pb_detail": CAPTION_PB_DETAIL, "pb_hist": CAPTION_PB_HIST,
                "pb_hist_rgb": CAPTION_PB_HIST, "pb_none": CAPTION_PB_NONE,
                "menu": CAPTION_MENU}
    PAGE_ORDER = ("status", "panel", "select")
    SOURCES = {"status": "manual 印刷 p.10 (PDF p.12)",
               "panel": "manual 印刷 p.12 (PDF p.14)",
               "select": "manual 印刷 p.13 (PDF p.15)",
               "liveview": "manual 印刷 p.11 (PDF p.13)",
               "pb_std": "manual 印刷 p.14 (PDF p.16)",
               "pb_select": "manual 印刷 p.14 (PDF p.16)",
               "pb_detail": "manual 印刷 p.14–15 (PDF p.16–17)",
               "pb_hist": "manual 印刷 p.15 (PDF p.17)",
               "pb_hist_rgb": "manual 印刷 p.15 (PDF p.17)",
               "pb_none": "manual 印刷 p.14 (PDF p.16)",
               "menu": "manual 印刷 p.19 (PDF p.21) layout + 印刷 p.20–26 (PDF p.22–28) menu list · host demo menu P2"}

    def __init__(self, png_path):
        self.png_path = png_path
        self.page = "status"
        self.caption = CAPTION
        self.panel_variant = "A"          # m76：A / LV / C（仅在 page=='panel' 时 4WL/4WR 循环；宿主演示）
        self.host_params = HostParams()    # v22：宿主参数演示（未调整时=各屏手册示例；只影响 Status/Live View 重绘）
        self.host_dials = HostDials(self.host_params)   # v23：独立前/后虚拟拨轮（各自 target；宿主演示）
        self._before_live = "status"
        self._before_playback = "status"
        self._before_menu = "status"
        self._menu = HostMenuModel()
        self._pb_mode = "pb_std"
        self._pb_sel = 0
        self._pb_detail_part = 1
        self._pb_detail_kind = "still"

    def _menu_values(self):
        """菜单值表：当前页签根行（A1 跟 HostParams；其它页签默认/子项数）与子菜单（前三项 HostParams + PEF）。"""
        return (hostmenu_tab_values(self._menu.tab_code, self.host_params),
                hostmenu_submenu_values(self.host_params))

    def _render(self, page):
        if page == "menu":
            rv, sv = self._menu_values()
            m = self._menu
            im = render_menu(layer=m.layer, root_selected=m.root_index, sub_selected=m.sub_index,
                             root_values=rv, sub_values=sv, notice=m.notice, tab_code=m.tab_code,
                             detail_item_id=m.detail_item_id, detail_index=m.detail_index)
        elif page == "status":
            im = render_status(values=self.host_params.status_values())
        elif page == "panel":
            _panel_ov = self.host_params.panel_overrides()
            if self.panel_variant == "LV":
                im = render_panel_lv(values=_panel_ov) if _panel_ov else render_panel_lv()
            elif self.panel_variant == "C":
                im = render_panel_c(values=_panel_ov) if _panel_ov else render_panel_c()
            else:
                im = render_panel(values=_panel_ov) if _panel_ov else render_panel()
            # v27：有 changed 的 host 覆盖格时，caption 追加『宿主改值格：…』说明；无覆盖=原 caption。
            self.caption = panel_host_caption(self.panel_variant, PANEL_CAPTIONS[self.panel_variant], _panel_ov)
        elif page == "select":
            im = render_info_select(values=self.host_params.status_values())
        elif page == "liveview":
            _ov = self.host_params.liveview_overrides()
            im = render_liveview(values=_ov) if _ov else render_liveview()
        elif page == "pb_std":
            im = render_pb_standard()
        elif page == "pb_none":
            im = render_pb_none()
        elif page == "pb_select":
            im = render_pb_select(self._pb_sel)
        elif page == "pb_hist":
            im = render_pb_hist("bright")
        elif page == "pb_hist_rgb":
            im = render_pb_hist("rgb")
        elif page == "pb_detail":
            if self._pb_detail_kind == "movie":
                im = render_pb_detail_movie()
            else:
                im = render_pb_detail(self._pb_detail_part)
        else:
            raise ValueError("未知页面 %r（可选 status/panel/select/liveview/pb_*）" % (page,))
        im.save(self.png_path)
        info = {"page": page, "example_values": True, "source": self.SOURCES[page],
                "host_params": self.host_params.status_values(),
                "host_param_overrides": list(self.host_params.changed_keys()),
                "host_dial_targets": {d: self.host_dials.target(d) for d in DIAL_ORDER}}
        if page == "menu":
            m = self._menu
            rv, sv = self._menu_values()
            tab = m.current_tab()
            det_children = m.detail_children()
            det_parent = None
            if m.layer == DETAIL_LAYER:
                det_parent = next((it for it in m.root_items() if it["id"] == m.detail_item_id), None)
            info["menu_layer"] = m.layer
            info["menu_tab"] = m.tab_code
            info["menu_tab_title"] = tab["title"]
            info["menu_tab_ordinal"] = m.tab_ordinal()
            info["menu_tab_count"] = m.tab_count()
            info["menu_category"] = m.current_category()["id"]
            info["menu_category_title"] = m.current_category()["title"]
            info["menu_manual_pages"] = tab["pages"]
            info["menu_tab_total"] = len(MENU_TAB_ORDER)
            info["root_selected"] = m.root_index
            info["root_row_count"] = len(m.root_items())
            info["sub_selected"] = m.sub_index
            info["root_item"] = m.root_items()[m.root_index]["id"]
            info["sub_item"] = SUBMENU_ITEMS[m.sub_index]["id"] if m.layer == SUBMENU_LAYER else None
            info["detail_parent"] = m.detail_item_id if m.layer == DETAIL_LAYER else None
            info["detail_parent_label"] = det_parent["label"] if det_parent else None
            info["detail_selected"] = m.detail_index if m.layer == DETAIL_LAYER else None
            info["detail_item"] = m.current_item()["id"] if m.layer == DETAIL_LAYER else None
            info["detail_rows"] = [ch["label"] for ch in det_children]
            info["detail_values"] = [str(ch.get("default", "-")) for ch in det_children]
            info["notice"] = m.notice
            info["menu_kind"] = "host_demo_menu"
            info["menu_scope"] = ("P2 host demo: manual print p.19 (PDF p.21) layout + read-only catalog "
                                  "from manual print p.20-26 (PDF p.22-28): 5 categories / 14 tabs (A1-A4, B1, C1, D1-D4, "
                                  "E1-E4); 91 top-level rows + 60 group child rows (incl. E-Dial 12 exposure-mode rows + "
                                  "Rotation Direction, D1 LCD Display, A3 Live View Composition Adjust.); rows read-only except "
                                  "Image Capture Settings submenu edits 3 HostParams (+PEF example); icon-only/long defaults "
                                  "ASCII-summarized or '-'; manual defaults are not live camera settings; not the real menu tree")
            info["root_values"] = dict(rv)
            info["submenu_values"] = list(sv)
        elif page == "select":
            info["options"] = list(INFO_SELECT_VIEWFINDER)
            info["select_implemented"] = False
        elif page == "panel":
            # m76：Control Panel 三变体（宿主演示；4WL/4WR 在 panel 页循环 A→LV→C→A）
            v = self.panel_variant
            info["panel_variant"] = v
            info["fields_drawn"] = {"A": len(PANEL_A_IDS), "LV": len(PANEL_LV_IDS), "C": len(PANEL_C_IDS)}[v]
            info["fields_total"] = len(PANEL_ITEMS)
            info["variant_key"] = "4WL/4WR (host demo)"
            info["panel_host_overrides"] = dict(_panel_ov)
            info["panel_host_fields"] = panel_host_fields(v, _panel_ov)
        elif page == "liveview":
            info["fields"] = len(LIVEVIEW_ITEMS)
            info["live_view_placeholder"] = True
        elif page.startswith("pb_"):
            # m60：Playback 组——回放画面全部为占位；数值手册示例；不是固件像素
            info["playback_image_placeholder"] = True
            if page == "pb_select":
                info["options"] = list(PB_DISPLAY_MODES)
                info["selected"] = self._pb_sel
                # m75（审计清理）：select_implemented 是历史字段；host_demo_only=True 明确它仅宿主 4WL/4WR/4WOK 演示，
                # 不是固件 C/D/E 选择。非 Playback 的 Shooting Info Display selection 仍是 select_implemented=False。
                info["select_implemented"] = True
                info["host_demo_only"] = True
            elif page in ("pb_hist", "pb_hist_rgb"):
                info["fields"] = len(PB_HIST_ITEMS)
                info["hist_kind"] = "bright" if page == "pb_hist" else "rgb"
            elif page == "pb_detail":
                # m61：Still 两页 46 项；m62：Movies 28 项（KEY91 切 Still/Movies 宿主示例；真机按媒体自动）
                movie = (self._pb_detail_kind == "movie")
                info["detail_implemented"] = True
                info["detail_kind"] = "movie" if movie else "still"
                info["detail_part"] = 1 if movie else self._pb_detail_part
                info["detail_pages"] = 1 if movie else 2
                # m75（审计）：fields_drawn 是 DETAILED_*_IDS 清单长度（manifest），不是逐次渲染调用计数；
                # 逐调用点核对/像素守卫另见 tests 与 m61/m62/m70 报告。
                info["fields_drawn"] = len(DETAILED_MOVIE_IDS) if movie else len(DETAILED_STILL_IDS)
                info["fields_total"] = len(DETAILED_ITEMS)
                if movie:
                    info["fields_on_page"] = len(DETAILED_MOVIE_IDS)
                else:
                    info["fields_on_page"] = len(DETAILED_STILL_P1_IDS) if self._pb_detail_part == 1 else 15
                info["movies_implemented"] = True
        return {"kind": "image", "path": str(self.png_path), "size": im.size, "info": info}

    def capture(self):
        return self._render(self.page)

    # ---- v22：宿主参数台 + 窗口按键说明（只读本示意屏状态；不碰固件）---------
    def host_param_rows(self):
        """给 Tk 参数台的行：16 项（5 组）；未调整时为手册示例默认。"""
        return self.host_params.rows()

    def host_param_groups(self):
        """给 Tk 参数台分组的行：((group_id, 中文组名, rows 元组), ...)，5 组。"""
        return self.host_params.group_rows()

    def adjust_host_param(self, key, delta):
        """宿主参数步进（-1/+1）；返回是否变化。仅影响 Status/Info selection/Live View 的重绘示意值。

        v23 M82：曝光模式 changed 时，拨轮目标自动套用该模式的 E-Dial 默认表（宿主简化；
        如 Tv 前→快门/后未指派；仍可手动 ◀/▶ 改；不是固件 E-Dial 设置）。
        """
        changed = self.host_params.step(key, delta)
        if changed and key == "exposure_mode":
            self.host_dials.apply_mode_defaults()
        return changed

    def set_host_param(self, key, value):
        """把单个宿主参数直接设为某值（控制窗模式拨盘/对焦按钮）；exposure_mode changed 时同 adjust 钩子套默认表。"""
        changed = self.host_params.set_value(key, value)
        if changed and key == "exposure_mode":
            self.host_dials.apply_mode_defaults()
        return changed

    def reset_host_param(self, key):
        """把单个宿主参数恢复手册示例；reset exposure_mode 时把拨轮目标也套回 P 默认。返回是否变化。"""
        changed = self.host_params.reset_key(key)
        if changed and key == "exposure_mode":
            self.host_dials.apply_mode_defaults("P")     # review m1：与 adjust 后置钩子一致
        return changed

    def reset_host_params(self):
        """清空全部宿主参数 override，并把拨轮目标套回 P 默认；返回值或目标是否有任何变化。"""
        changed = False
        if self.host_params.changed_keys():
            self.host_params.reset()
            changed = True
        if self.host_dials.apply_mode_defaults("P"):     # review m2：只改过目标也算复位
            changed = True
        return changed

    # ---- v23：独立虚拟前/后拨轮（纯逻辑 hostdials.py；只读本示意屏状态，不碰固件）-------
    def host_dial_rows(self):
        """给 Tk 的两只拨轮行（dial/label/target/target_label/value/changed/index/count/angle）。"""
        return self.host_dials.rows()

    def turn_host_dial(self, dial, delta):
        """转 dial 一格：step 该拨轮自己的 target 参数；若目标是 exposure_mode，changed 后按 E-Dial 默认表重套目标。"""
        return self.host_dials.turn(dial, delta)

    def cycle_host_dial_target(self, dial, step=1):
        """拨轮目标在 16 参数 + 未指派里循环（宿主指派）；返回新 target。不改屏幕。"""
        return self.host_dials.cycle_target(dial, step)

    def assign_host_dial(self, dial, key):
        """把 dial 的目标设为 key（16 参数之一或 None）；返回是否变化。不改屏幕。"""
        return self.host_dials.assign(dial, key)

    def reset_host_dial_target(self, dial):
        return self.host_dials.reset_target(dial)

    def reset_host_dial_targets(self):
        return self.host_dials.reset_targets()

    def apply_host_dial_mode_defaults(self):
        """按当前曝光模式的 E-Dial 默认表（宿主简化）重套前/后目标；返回是否变化。"""
        return self.host_dials.apply_mode_defaults()

    def reset_host_dial_value(self, dial):
        """轮心点击：把该拨轮 target 恢复手册示例；返回是否 changed。"""
        return self.host_dials.reset_value(dial)

    def key_help_text(self):
        """v22/v34：返回 (title, body) 供窗口常驻「按键说明」显示；按 page/panel_variant 给上下文 + 13 键图例。"""
        page = self.page
        if page == "status":
            title = "Status Screen（状态屏）"
            ctx = "当前：状态屏（手册示例值；可用下方虚拟前/后拨轮或参数台改 16 项宿主参数）。DISP → Control Panel；LIVE → Live View 页；PLAY → Playback 组；4WL/4WR/4WOK 在状态屏无动作；MENU → 宿主演示菜单。"
        elif page == "panel":
            v = self.panel_variant
            if v == "LV":
                title = "Control Panel · Live View 面板（24/28）"
                ctx = "当前：Control Panel · Live View 面板。DISP → Shooting Info Display selection；4WR 右 → C 模式；4WL 左 → A 模式；LIVE → Live View 页；PLAY → Playback 组；MENU → 宿主演示菜单。"
            elif v == "C":
                title = "Control Panel · C 模式（20/28）"
                ctx = "当前：Control Panel · C 模式。DISP → Shooting Info Display selection；4WR 右 → A 模式；4WL 左 → Live View 面板；LIVE → Live View 页；PLAY → Playback 组；MENU → 宿主演示菜单。"
            else:
                title = "Control Panel · A 模式（24/28）"
                ctx = "当前：Control Panel · A 模式。DISP → Shooting Info Display selection；4WR 右 → Live View 面板；4WL 左 → C 模式；LIVE → Live View 页；PLAY → Playback 组；MENU → 宿主演示菜单。"
        elif page == "select":
            title = "Shooting Info Display selection"
            ctx = "当前：Shooting Info Display selection（仅显示 4 选项；C/D/E 选择未实现）。DISP → Status；LIVE → Live View 页；PLAY → Playback；4WL/4WR 无动作；MENU → 宿主演示菜单。"
        elif page == "liveview":
            title = "Live View 页（占位 HUD）"
            ctx = "当前：Live View 页（占位 HUD，不是真实取景）。LIVE → 返回进入前页面；DISP 在本页无动作；4WL/4WR/4WOK 无动作；PLAY → Playback 组；MENU → 宿主演示菜单。"
        elif page == "menu":
            m = self._menu
            if m.layer == DETAIL_LAYER:
                parent = next((it for it in m.root_items() if it["id"] == m.detail_item_id), None)
                plabel = parent["label"] if parent else m.detail_item_id
                title = "Menu（宿主演示菜单 P2）· 只读目录 · %s" % plabel
                ctx = ("当前：宿主演示 P2 只读目录子页 %s（%s；手册默认/示例值，非实时相机设置，不改任何参数）。"
                       "4WU/4WD 选子项（循环）；4WL/4WR/4WOK 仅提示只读不改值；MENU 返回根页；其它键不动作。" % (plabel, m.current_tab()["pages"]))
            elif m.layer == SUBMENU_LAYER:
                title = "Menu（宿主演示）· Image Capture Settings 子菜单"
                ctx = ("当前：宿主演示菜单 · Image Capture Settings 子菜单（手册 印刷 p.19 / PDF p.21 近似；示例条目/非真机菜单树）。"
                       "4WU/4WD 选子项；4WL/4WR 改值（File Format / JPEG Recorded Pixels / JPEG Quality 接宿主参数；RAW File Format 仅 PEF 示例）；"
                       "4WOK 确认回根页；MENU 取消回根页；其它键不动作。")
            else:
                title = "Menu（宿主演示菜单 P2）· %s" % m.current_tab()["title"]
                ctx = ("当前：宿主演示菜单 P2 · %s（%s；印刷 p.20–26/PDF p.22–28 的 5 类 14 页签只读目录；非真机菜单树/非实时设置/非固件像素）。"
                       "4WU/4WD 选行；4WL/4WR 切页签（14 页签跨类别循环，替代真机 Q/R 的宿主演示）；"
                       "4WOK 进 Image Capture Settings 子菜单或只读组子页/提示；MENU 退出回原页；其它键不动作。"
                       % (m.current_tab()["title"], m.current_tab()["pages"]))
        elif page == "pb_select":
            title = "Playback · selection 浮层（宿主演示）"
            ctx = "当前：Playback · selection 浮层（5 项）。4WL/4WR → 移动高亮；4WOK → 确认所选模式；DISP → 取消回原页；PLAY → 退出 Playback；LIVE 无动作。"
        elif page == "pb_detail":
            title = "Playback · Detailed Information Display"
            ctx = "当前：Playback · Detailed（Still 46 项两页 / Movies 28 项）。4WR/4WL → Still p1/Page2 翻页（Movies 单页无动作）；KEY91 → 切 Still↔Movies（宿主示例）；DISP → 5 项浮层；PLAY → 退出 Playback；MENU → 宿主演示菜单（B1；退出回原回放页）。"
        elif page in ("pb_hist", "pb_hist_rgb"):
            title = "Playback · Histogram Display"
            ctx = "当前：Playback · Histogram（%s；直方图为示意柱）。4WL/4WR → 切 Brightness↔RGB；DISP → 5 项浮层；PLAY → 退出 Playback；MENU → 宿主演示菜单（B1；退出回原回放页）。" % ("Brightness" if page == "pb_hist" else "RGB")
        elif page == "pb_std":
            title = "Playback · Standard"
            ctx = "当前：Playback · Standard（回放画面占位）。DISP → 5 项 selection 浮层；PLAY → 退出 Playback 回原页；MENU → 宿主演示菜单（从 Playback 分类 B1 起；退出回原回放页）；4WL/4WR/4WOK 在本页无动作。"
        elif page == "pb_none":
            title = "Playback · No Information Display"
            ctx = "当前：Playback · No Information Display。DISP → 5 项 selection 浮层；PLAY → 退出 Playback；MENU → 宿主演示菜单（B1；退出回原回放页）；4WL/4WR/4WOK 无动作。"
        else:
            title = page
            ctx = "当前页：%s。" % page
        return ("按键说明 · " + title, ctx + "\n" + REALSCREEN_KEY_LEGEND)

    def _enter_playback(self, page):
        self._before_playback = page
        self._pb_mode = "pb_std"
        self._pb_sel = 0
        self._pb_detail_part = 1
        self._pb_detail_kind = "still"
        self.page = "pb_std"
        self.caption = self.CAPTIONS[self.page]
        return True

    def _restore_origin_caption(self):
        """从宿主菜单退出回 _before_menu 时，按原页/变体/Playback 媒体状态恢复 caption（v35 P2）。"""
        if self.page == "panel":
            # panel 的正常 caption 可能带 changed-only「宿主改值格」后缀（m76/v27）；退出菜单立即还原完整文案。
            self.caption = panel_host_caption(self.panel_variant, PANEL_CAPTIONS[self.panel_variant],
                                              self.host_params.panel_overrides())
        elif self.page == "pb_detail" and self._pb_detail_kind == "movie":
            self.caption = CAPTION_PB_DETAIL_MOVIE
        else:
            self.caption = self.CAPTIONS[self.page]

    def _handle_playback_key(self, name):
        """Playback 内的宿主演示按键（m60）：KEY8F 浮层开关 / 4WL 4WR 4WOK；LIVE 忽略。"""
        if name == "KEY8F":
            if self.page == "pb_select":
                self.page = self._pb_mode          # 取消：回上次确认的模式
            else:
                if self.page in PB_MODE_PAGES:
                    self._pb_sel = PB_MODE_PAGES.index(self.page)
                self.page = "pb_select"
            # m65/M1：从浮层取消回 pb_detail 时，caption 必须跟 _pb_detail_kind 走；
            # CAPTIONS["pb_detail"] 固定是 Still，movie 状态会得到“Movies 画面 + Still caption”。
            if self.page == "pb_detail" and self._pb_detail_kind == "movie":
                self.caption = CAPTION_PB_DETAIL_MOVIE
            else:
                self.caption = self.CAPTIONS[self.page]
            return True
        if self.page == "pb_select":
            if name in ("4WL", "4WR"):
                step = -1 if name == "4WL" else 1
                self._pb_sel = (self._pb_sel + step) % len(PB_DISPLAY_MODES)
                return True
            if name == "4WOK":
                self._pb_mode = PB_MODE_PAGES[self._pb_sel]
                if self._pb_mode == "pb_detail":
                    self._pb_detail_part = 1          # 每次确认进入 Detailed 从 Still p1 起（m61）
                    self._pb_detail_kind = "still"      # m62：默认 Still 示例
                else:
                    self._pb_detail_kind = "still"       # m65：离开 Detailed 不留 movie 残留
                self.page = self._pb_mode
                self.caption = self.CAPTIONS[self.page]
                return True
            return False
        if name == "KEY91" and self.page == "pb_detail":
            # m62：宿主示例切换 Still ↔ Movies（真机按媒体类型自动；KEY91=0x21 未定名，不是真机切媒体键）
            self._pb_detail_kind = "movie" if self._pb_detail_kind == "still" else "still"
            self._pb_detail_part = 1
            self.caption = CAPTION_PB_DETAIL_MOVIE if self._pb_detail_kind == "movie" else CAPTION_PB_DETAIL
            return True
        if name in ("4WL", "4WR"):
            if self.page in ("pb_hist", "pb_hist_rgb"):
                self.page = "pb_hist_rgb" if self.page == "pb_hist" else "pb_hist"
                self._pb_mode = self.page
                self.caption = self.CAPTIONS[self.page]
                return True
            if self.page == "pb_detail":
                # m61：Detailed Still 翻页（4WR → Page 2；4WL → 第 1 页；边界 no-op False）；m62：Movies 单页不翻
                if self._pb_detail_kind == "movie":
                    return False
                want = 2 if name == "4WR" else 1
                if want == self._pb_detail_part:
                    return False
                self._pb_detail_part = want
                return True
            return False
        return False

    def _handle_menu_key(self, name):
        """v34.0/v35.0 P2：宿主演示菜单页（page=='menu'）的按键。

        - 4WU/4WD：root 当前页签目录行 / image_capture 4 子项 / detail 只读子项上下移（循环）；
        - 4WOK：root → Image Capture Settings 进子菜单；含组子项→只读 detail 子页；其余行→提示（不假装有子页）；
          子菜单→确认回 root；detail→只读提示不改值；
        - 4WL/4WR：root→切换页签（14 页签跨类别循环，替代真机 Q/R 的宿主演示）；
          image_capture→改 HostParams（RAW 仅提示）；detail→只读提示不改值；
        - MENU(KEY90)：子页/只读页取消回 root；root 退出回进入前页面（原页/变体/Playback 状态保留）。
        其它键（DISP/LIVE/PLAY/AF/S1/S2/KEY91 等）在菜单页一律不动作（False）。
        """
        m = self._menu
        if name == "KEY90":
            res = m.back()
            if res == "exit":
                self.page = self._before_menu
                self._restore_origin_caption()
            return True
        if name == "4WU":
            m.move(-1)
            return True
        if name == "4WD":
            m.move(1)
            return True
        if name == "4WOK":
            m.enter()
            return True
        if name in ("4WL", "4WR"):
            delta = -1 if name == "4WL" else 1
            if m.layer == ROOT_LAYER:
                m.switch_tab(delta)
            else:
                m.adjust(self.host_params, delta)
            return True
        return False

    def handle_key(self, name):
        """宿主界面演示按键（m49/m50/m60）。

        - PLAY（宿主演示键，不是真机 Playback(3)）：非 Playback → 进入 pb_std（记住原页）；Playback 内 → 回原页。
          不加入 MATRIX_LABELS / DIRECT_KEY_MODES，走 app._on_direct_without_fold，不碰固件状态。
        - 非 Playback：LIVE 进出 liveview 回原页；KEY8F 三态循环 status→panel→select→status；liveview 页 KEY8F 不动作。
        - v34.0/v35.0 P2：KEY90(MENU) 在 status/panel/select/liveview 进入宿主演示菜单（A1 起）；
          在 Playback 内进入宿主演示菜单（Playback 分类 B1 起）；记住 _before_menu，退出按原页/变体/媒体状态恢复。
        - Playback 内：KEY8F 开/关 selection 浮层；浮层内 4WL/4WR 移高亮、4WOK 确认（宿主演示 ◀/▶/OK）；
          非浮层 4WL/4WR 在 Histogram 页切 Brightness↔RGB；LIVE 忽略（False）；PLAY 退出整组回原页。
        其它键一律不动作（False）。
        """
        if self.page == "menu":
            return self._handle_menu_key(name)
        if name == "KEY90":
            self._before_menu = self.page
            self._menu = HostMenuModel(tab="B1" if self.page.startswith("pb_") else "A1")
            self.page = "menu"
            self.caption = CAPTION_MENU
            return True
        if name == "PLAY":
            if self.page.startswith("pb_"):
                self.page = self._before_playback
                if self.page == "panel":
                    self.panel_variant = "A"             # m76：从 Playback 回 panel 复位 A
                self.caption = self.CAPTIONS[self.page]
                self._pb_detail_kind = "still"           # m65：离开 Playback 不留 movie 残留
                return True
            if self.page == "panel":
                self.panel_variant = "A"                 # m76：离开 panel 进 Playback 复位 A
            return self._enter_playback(self.page)
        if self.page.startswith("pb_"):
            return self._handle_playback_key(name)
        # m76：Control Panel 三变体（仅 page=="panel"；4WR 前进 4WL 后退 A→LV→C→A；宿主演示，非真机切面板键）
        if self.page == "panel" and name in ("4WL", "4WR"):
            i = PANEL_VARIANTS.index(self.panel_variant)
            step = 1 if name == "4WR" else -1
            self.panel_variant = PANEL_VARIANTS[(i + step) % len(PANEL_VARIANTS)]
            self.caption = PANEL_CAPTIONS[self.panel_variant]
            return True
        if name == "LIVE":
            if self.page == "liveview":
                self.page = self._before_live
                if self.page == "panel":
                    self.panel_variant = "A"             # m76：回 panel 复位 A
            else:
                if self.page == "panel":
                    self.panel_variant = "A"             # m76：离开 panel 复位 A
                self._before_live = self.page
                self.page = "liveview"
            self.caption = self.CAPTIONS[self.page]
            return True
        if name == "KEY8F" and self.page != "liveview":
            i = self.PAGE_ORDER.index(self.page)
            if self.page == "panel":
                self.panel_variant = "A"                 # m76：离开 panel 复位 A
            self.page = self.PAGE_ORDER[(i + 1) % len(self.PAGE_ORDER)]
            if self.page == "panel":
                self.panel_variant = "A"                 # m76：进入 panel 必为 A
            self.caption = self.CAPTIONS[self.page]
            return True
        return False


def _demo(outdir):
    """自检/文档用：把四屏 + Playback 组 PNG 存出来。"""
    import pathlib
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    render_status().save(out / "k3ii_realscreen_status.png")
    render_panel().save(out / "k3ii_realscreen_panel.png")
    render_info_select().save(out / "k3ii_realscreen_select.png")
    render_liveview().save(out / "k3ii_realscreen_liveview.png")
    render_pb_standard().save(out / "k3ii_realscreen_pb_standard.png")
    render_pb_select(0).save(out / "k3ii_realscreen_pb_select.png")
    render_pb_hist("bright").save(out / "k3ii_realscreen_pb_hist.png")
    render_pb_hist("rgb").save(out / "k3ii_realscreen_pb_hist_rgb.png")
    render_pb_detail(1).save(out / "k3ii_realscreen_pb_detail_p1.png")
    render_pb_detail(2).save(out / "k3ii_realscreen_pb_detail_p2.png")
    render_pb_detail_movie().save(out / "k3ii_realscreen_pb_detail_movie.png")
    render_pb_none().save(out / "k3ii_realscreen_pb_none.png")
    return out

if __name__ == "__main__":
    import sys
    where = sys.argv[1] if len(sys.argv) > 1 else "."
    print(_demo(where))
