# -*- coding: utf-8 -*-
"""v35.0 Phase C C1：宿主窗口视口纯逻辑 + Win32 工作区/DPI 诊断（不创建窗口、不碰固件）。

诚实边界：
  * 仅计算宿主 Tk 窗口的适配策略/诊断信息；不改变固件、镜像、检查点、引擎或示意屏像素。
  * `get_screen_size/get_work_area/get_dpi_ratio` 在 Windows 用只读 Win32 API（GetSystemMetrics / 
    SystemParametersInfoW(SPI_GETWORKAREA) / GetDpiForSystem）；无 API/异常时回退到给定屏幕或默认 2560×1440。
  * 本机（2560×1440@96DPI，未声明 DPI 感知）实测：screen 2560×1440，work area 2560×1392（任务栏 48px），
    dpi_ratio 1.0。`--sim-workarea` 只是诊断/测试模拟，报告里显式 `simulated: true`，不冒充真实显示器。
"""

import ctypes
import math
import os
import sys

VIEWPORT_SCHEMA = "ui-viewport-v1"
DEFAULT_SCREEN = (2560, 1440)
DESIGN_MAIN = (1034, 1293)       # v34.1 锁定的 realscreen Tk 客户区设计尺寸
MAIN_CHROME = (16, 40)          # 估算：窗口边框+标题栏余量（宽 16，高 40）
VIEW_MARGIN = 8                 # 距工作区边缘留白
VIEW_FULL = "full"
VIEW_COMPACT = "compact"
UI_SCALE_DEFAULT = "auto"
UI_SCALE_MIN = 0.75
UI_SCALE_MAX = 2.0
SPI_GETWORKAREA = 0x0030


def _as_int_pair(value, name):
    try:
        a, b = value
        a, b = int(a), int(b)
    except Exception:
        raise ValueError("%s 需为两个整数: %r" % (name, value))
    if a <= 0 or b <= 0:
        raise ValueError("%s 需为正数: %r" % (name, value))
    return a, b


def normalize_work_area(value):
    """把 (w,h) 或 (left,top,w,h) 归一为 (left,top,w,h)，并校验尺寸为正整数。"""
    try:
        items = tuple(value)
    except Exception:
        raise ValueError("work_area 非法: %r" % (value,))
    if len(items) == 2:
        w, h = _as_int_pair(items, "work_area")
        return (0, 0, w, h)
    if len(items) == 4:
        try:
            l, t, w, h = (int(v) for v in items)
        except Exception:
            raise ValueError("work_area 需为 4 个整数: %r" % (value,))
        if w <= 0 or h <= 0:
            raise ValueError("work_area 宽高需为正: %r" % (value,))
        return (l, t, w, h)
    raise ValueError("work_area 需为 (w,h) 或 (left,top,w,h): %r" % (value,))


def parse_sim_workarea(text):
    """解析 `--sim-workarea WxH`（如 `1366x728`）为 `(0,0,W,H)`；只用于诊断/模拟，显式标记 simulated。"""
    s = str(text).strip().lower().replace("×", "x")
    parts = s.split("x")
    if len(parts) != 2:
        raise ValueError("sim-workarea 格式应为 WxH（如 1366x728）: %r" % (text,))
    try:
        w, h = int(parts[0]), int(parts[1])
    except Exception:
        raise ValueError("sim-workarea 宽高需为整数: %r" % (text,))
    if w < 320 or h < 240:
        raise ValueError("sim-workarea 过小（至少 320x240）: %r" % (text,))
    return (0, 0, w, h)


def _user32():
    if os.name != "nt":
        return None
    try:
        return ctypes.windll.user32
    except Exception:
        return None


def get_screen_size():
    """只读 Win32 主屏尺寸；非 Windows/失败回退 DEFAULT_SCREEN。"""
    u = _user32()
    if u is not None:
        try:
            w, h = int(u.GetSystemMetrics(0)), int(u.GetSystemMetrics(1))
            if w > 0 and h > 0:
                return (w, h)
        except Exception:
            pass
    return DEFAULT_SCREEN


def get_work_area(screen=None):
    """主屏工作区 `(left,top,width,height)`：Windows SPI_GETWORKAREA；失败回退整屏 (0,0,sw,sh)。"""
    sw, sh = _as_int_pair(screen, "screen") if screen is not None else get_screen_size()
    u = _user32()
    if u is not None:
        try:
            class _RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
            rect = _RECT()
            spi = u.SystemParametersInfoW
            spi.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
            spi.restype = ctypes.c_int
            ok = spi(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
            w, h = int(rect.right - rect.left), int(rect.bottom - rect.top)
            if ok and w >= 320 and h >= 240:
                return (int(rect.left), int(rect.top), w, h)
        except Exception:
            pass
    return (0, 0, int(sw), int(sh))


def get_dpi_ratio(root=None):
    """DPI 比例（相对 96 DPI）。优先 root.winfo_fpixels('1i')/96；无 root 时 Win32 GetDpiForSystem/96；否则 1.0。"""
    if root is not None:
        try:
            px = float(root.winfo_fpixels("1i"))
            if math.isfinite(px) and px > 0:
                return round(max(0.5, min(4.0, px / 96.0)), 3)
        except Exception:
            pass
    u = _user32()
    if u is not None:
        try:
            fn = u.GetDpiForSystem
            fn.argtypes = []
            fn.restype = ctypes.c_uint
            dpi = int(fn())
            if dpi > 0:
                return round(max(0.5, min(4.0, dpi / 96.0)), 3)
        except Exception:
            pass
    return 1.0


def resolve_ui_scale(spec=UI_SCALE_DEFAULT, dpi_ratio=1.0):
    """解析 UI 缩放：'auto'/None → 夹取 dpi_ratio 到 [0.75,2.0]；显式数字需在范围内（非法抛 ValueError）。"""
    try:
        dpi = float(dpi_ratio)
    except Exception:
        dpi = 1.0
    if not math.isfinite(dpi) or dpi <= 0:
        dpi = 1.0
    if spec is None or str(spec).strip().lower() in ("", "auto"):
        return round(max(UI_SCALE_MIN, min(UI_SCALE_MAX, dpi)), 2)
    try:
        v = float(spec)
    except Exception:
        raise ValueError("ui-scale 需为 auto 或 %.2f..%.2f 的数字: %r" % (UI_SCALE_MIN, UI_SCALE_MAX, spec))
    if not math.isfinite(v) or v < UI_SCALE_MIN or v > UI_SCALE_MAX:
        raise ValueError("ui-scale 超出范围 %.2f..%.2f: %r" % (UI_SCALE_MIN, UI_SCALE_MAX, spec))
    return round(v, 2)


def classify_viewport(work_area, design=DESIGN_MAIN, chrome=MAIN_CHROME, margin=VIEW_MARGIN):
    """工作区能否放下设计主窗（加窗框/标题余量+留白）：能→'full'，否则→'compact'。"""
    _l, _t, w, h = normalize_work_area(work_area)
    dw, dh = _as_int_pair(design, "design")
    m = max(0, int(margin))
    ch = int(tuple(chrome)[1]) if chrome is not None else 0
    full = (dw + 2 * m <= w) and (dh + ch + 2 * m <= h)
    return VIEW_FULL if full else VIEW_COMPACT


def fit_main_size(work_area, design=DESIGN_MAIN, chrome=MAIN_CHROME, margin=VIEW_MARGIN):
    """适配后的主窗客户区尺寸（不超过工作区-窗框-留白；不放大超过设计尺寸）。"""
    _l, _t, w, h = normalize_work_area(work_area)
    dw, dh = _as_int_pair(design, "design")
    m = max(0, int(margin))
    ch = int(tuple(chrome)[1]) if chrome is not None else 0
    max_w = max(1, w - 2 * m)
    max_h = max(1, h - ch - 2 * m)
    return (min(dw, max_w), min(dh, max_h))


def clamp_point(x, y, width, height, work_area, margin=VIEW_MARGIN):
    """把窗口左上角夹到工作区内（尽量保留原位置；放不下则贴左上留白）；返回 (x,y)。"""
    l, t, ww, hh = normalize_work_area(work_area)
    w, h = _as_int_pair((width, height), "window size")
    m = max(0, int(margin))
    x, y = int(x), int(y)
    if w + 2 * m <= ww:
        x = max(l + m, min(x, l + ww - m - w))
    else:
        x = l + m
    if h + 2 * m <= hh:
        y = max(t + m, min(y, t + hh - m - h))
    else:
        y = t + m
    return (x, y)


def clamp_positions(positions, sizes, work_area, margin=VIEW_MARGIN):
    """把 {id:(x,y)} 逐个夹到工作区内；sizes 可为 {id:(w,h)} 或 [(id,w,h),...]。返回新 dict。"""
    if isinstance(sizes, dict):
        size_map = {k: tuple(v) for k, v in sizes.items()}
    else:
        size_map = {wid: (w, h) for wid, w, h in sizes}
    out = {}
    for wid, pos in dict(positions or {}).items():
        if wid not in size_map:
            continue
        w, h = size_map[wid]
        out[wid] = clamp_point(pos[0], pos[1], w, h, work_area, margin=margin)
    return out


def work_area_for_root(root):
    """给 TkApp 用：显式 work_area_override/work_area 优先；真 Tk root（有 tk/winfo_id）读 Win32 工作区；
    测试 fake root（无 tk）回退其 screen 整屏，保持旧测试几何不变。"""
    override = getattr(root, "work_area_override", None)
    if override is None:
        override = getattr(root, "work_area", None)
    if override is not None:
        return normalize_work_area(override)
    try:
        sw, sh = int(root.winfo_screenwidth()), int(root.winfo_screenheight())
    except Exception:
        sw, sh = get_screen_size()
    if hasattr(root, "tk") and callable(getattr(root, "winfo_id", None)):
        return get_work_area((sw, sh))
    return (0, 0, int(sw), int(sh))


def viewport_info(root=None, ui_scale=UI_SCALE_DEFAULT, simulated_workarea=None):
    """诊断/`--ui-info` JSON 字典（schema ui-viewport-v1）；不改任何窗口/文件/固件。"""
    if root is not None:
        try:
            screen = (int(root.winfo_screenwidth()), int(root.winfo_screenheight()))
        except Exception:
            screen = get_screen_size()
    else:
        screen = get_screen_size()
    if simulated_workarea is not None:
        work = normalize_work_area(simulated_workarea)
        simulated = True
    elif root is not None:
        work = work_area_for_root(root)
        simulated = False
    else:
        work = get_work_area(screen)
        simulated = False
    dpi = get_dpi_ratio(root)
    eff = resolve_ui_scale(ui_scale, dpi)
    return {
        "schema": VIEWPORT_SCHEMA,
        "platform": sys.platform,
        "screen": [int(screen[0]), int(screen[1])],
        "work_area": [int(v) for v in work],
        "dpi_ratio": float(dpi),
        "ui_scale": str(ui_scale),
        "ui_scale_effective": float(eff),
        "design_main": [int(DESIGN_MAIN[0]), int(DESIGN_MAIN[1])],
        "chrome": [int(MAIN_CHROME[0]), int(MAIN_CHROME[1])],
        "margin": int(VIEW_MARGIN),
        "viewport_class": classify_viewport(work),
        "fit_main": [int(v) for v in fit_main_size(work)],
        "simulated": bool(simulated),
    }
