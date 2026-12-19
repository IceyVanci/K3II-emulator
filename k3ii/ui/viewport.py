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
from collections.abc import Mapping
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


def _integer(value, name, positive=False):
    """严格整数转换：拒绝 bool、非整数值 float、NaN/Inf；允许数字字符串（旧行为）。"""
    if isinstance(value, bool):
        raise ValueError("%s 不接受布尔值: %r" % (name, value))
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise ValueError("%s 需为整数: %r" % (name, value))
        out = int(value)
    elif isinstance(value, int):
        out = value
    elif isinstance(value, str):
        s = value.strip()
        if not s or any(ch not in "+-0123456789" for ch in s):
            raise ValueError("%s 需为整数: %r" % (name, value))
        try:
            out = int(s)
        except Exception:
            raise ValueError("%s 需为整数: %r" % (name, value))
    else:
        raise ValueError("%s 需为整数: %r" % (name, value))
    if positive and out <= 0:
        raise ValueError("%s 需为正数: %r" % (name, value))
    return out


def _as_int_pair(value, name, allow_zero=False):
    """严格取二元正整数（allow_zero 时可为 0，用于 chrome）。拒绝顶层字符串/映射。"""
    if isinstance(value, (str, bytes, bytearray, Mapping, set, frozenset)) or value is None:
        raise ValueError("%s 需为两个整数: %r" % (name, value))
    try:
        items = tuple(value)
    except Exception:
        raise ValueError("%s 需为两个整数: %r" % (name, value))
    if len(items) != 2:
        raise ValueError("%s 需为两个整数: %r" % (name, value))
    a = _integer(items[0], name, positive=not allow_zero)
    b = _integer(items[1], name, positive=not allow_zero)
    if not allow_zero and (a <= 0 or b <= 0):
        raise ValueError("%s 需为正数: %r" % (name, value))
    if allow_zero and (a < 0 or b < 0):
        raise ValueError("%s 不能为负: %r" % (name, value))
    return a, b


def _chrome_dims(chrome):
    if chrome is None:
        return 0, 0
    return _as_int_pair(chrome, "chrome", allow_zero=True)


def _margin(margin):
    if isinstance(margin, bool):
        raise ValueError("margin 需为非负整数: %r" % (margin,))
    m = _integer(margin if margin is not None else 0, "margin")
    if m < 0:
        raise ValueError("margin 不能为负: %r" % (margin,))
    return m


def normalize_work_area(value):
    """把 (w,h) 或 (left,top,w,h) 归一为 (left,top,w,h)，并严格校验整数/正尺寸。

    拒绝顶层字符串/bytes/映射/bool/NaN/非整 float；序列元素允许数字字符串（向后兼容测试）。
    """
    if isinstance(value, (str, bytes, bytearray, Mapping, set, frozenset)) or value is None:
        raise ValueError("work_area 非法: %r" % (value,))
    try:
        items = tuple(value)
    except Exception:
        raise ValueError("work_area 非法: %r" % (value,))
    if len(items) == 2:
        w, h = _as_int_pair(items, "work_area")
        return (0, 0, w, h)
    if len(items) == 4:
        l, t, w, h = (_integer(v, "work_area") for v in items)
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
    if not parts[0].isdigit() or not parts[1].isdigit():
        raise ValueError("sim-workarea 宽高需为整数: %r" % (text,))
    w, h = int(parts[0]), int(parts[1])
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


def _probe_screen_size():
    """只读 Win32 主屏尺寸；返回 (size, source)，source ∈ {'win32','fallback'}。"""
    u = _user32()
    if u is not None:
        try:
            w, h = int(u.GetSystemMetrics(0)), int(u.GetSystemMetrics(1))
            if w > 0 and h > 0:
                return (w, h), "win32"
        except Exception:
            pass
    return DEFAULT_SCREEN, "fallback"


def get_screen_size():
    """只读 Win32 主屏尺寸；非 Windows/失败回退 DEFAULT_SCREEN（来源见 viewport_info.screen_source）。"""
    return _probe_screen_size()[0]


def _probe_work_area(screen=None):
    """返回 (work_area, source)，source ∈ {'win32','fallback'}；真实工作区需宽≥320/高≥240 才接受。"""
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
                return (int(rect.left), int(rect.top), w, h), "win32"
        except Exception:
            pass
    return (0, 0, int(sw), int(sh)), "fallback"


def get_work_area(screen=None):
    """主屏工作区 `(left,top,width,height)`：Windows SPI_GETWORKAREA（需≥320×240）；失败回退整屏 (0,0,sw,sh)。
    回退来源可用 viewport_info.work_area_source 区分（'win32'/'fallback'/'simulated'）。"""
    return _probe_work_area(screen)[0]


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
    """解析 UI 缩放：'auto'/None/'' → dpi_ratio 夹到 [0.75,2.0]；显式数字需在范围内（非法抛 ValueError）。
    返回值统一 `round(value, 2)`（两位小数）；显式 NaN/Inf 也按非法抛 ValueError。
    """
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
        raise ValueError("ui-scale 超出范围 %.2f..%.2f（含非有限数）: %r" % (UI_SCALE_MIN, UI_SCALE_MAX, spec))
    return round(v, 2)


def classify_viewport(work_area, design=DESIGN_MAIN, chrome=MAIN_CHROME, margin=VIEW_MARGIN):
    """工作区能否放下设计主窗（含窗框宽 16/高 40 + 两侧留白）：能→'full'，否则→'compact'。"""
    _l, _t, w, h = normalize_work_area(work_area)
    dw, dh = _as_int_pair(design, "design")
    m = _margin(margin)
    cw, ch = _chrome_dims(chrome)
    full = (dw + cw + 2 * m <= w) and (dh + ch + 2 * m <= h)
    return VIEW_FULL if full else VIEW_COMPACT


def fit_main_size(work_area, design=DESIGN_MAIN, chrome=MAIN_CHROME, margin=VIEW_MARGIN):
    """适配后的主窗**客户区**尺寸：扣窗框宽 16/高 40 与两侧留白；不放大超过设计尺寸。"""
    _l, _t, w, h = normalize_work_area(work_area)
    dw, dh = _as_int_pair(design, "design")
    m = _margin(margin)
    cw, ch = _chrome_dims(chrome)
    max_w = max(1, w - cw - 2 * m)
    max_h = max(1, h - ch - 2 * m)
    return (min(dw, max_w), min(dh, max_h))


def expand_client_anchor(client_rect, chrome=MAIN_CHROME):
    """把 Tk 客户区矩形 (rootx,rooty,width,height) 保守扩成含窗框/标题栏的外框矩形。

    chrome=(cw,ch) 的分配：左右各 cw//2 与 cw-cw//2；上 ch-8、下 8（Windows 标题栏约 31px、边框各 1px）。
    用于面板避让/legacy 合法性校验，宁保守 1–8px 也不漏标题栏；不用于窗口自身 geometry。
    """
    ax, ay, aw, ah = (int(v) for v in client_rect)
    cw, ch = _chrome_dims(chrome)
    left = cw // 2
    top = max(0, ch - 8)
    return (ax - left, ay - top, aw + cw, ah + ch)


def clamp_point(x, y, width, height, work_area, margin=VIEW_MARGIN):
    """把窗口左上角夹到工作区内并尽量保留留白；返回 (x,y)。
    * 窗口该轴尺寸 ≤ 工作区：自动收缩该轴有效留白（`min(margin, (avail-size)//2)`），保证整窗不越界；
    * 窗口该轴大于工作区：无法全放下——贴工作区左/上缘 (l/t)，右/下溢出明确保留（不假装放得下）。
    """
    l, t, ww, hh = normalize_work_area(work_area)
    w, h = _as_int_pair((width, height), "window size")
    m = _margin(margin)
    x, y = int(x), int(y)
    if w <= ww:
        em = min(m, max(0, (ww - w) // 2))
        x = max(l + em, min(x, l + ww - em - w))
    else:
        x = l
    if h <= hh:
        em = min(m, max(0, (hh - h) // 2))
        y = max(t + em, min(y, t + hh - em - h))
    else:
        y = t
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
            screen_source = "root"
        except Exception:
            screen, screen_source = _probe_screen_size()
    else:
        screen, screen_source = _probe_screen_size()
    if simulated_workarea is not None:
        work = normalize_work_area(simulated_workarea)
        simulated = True
        work_source = "simulated"
    elif root is not None:
        override = getattr(root, "work_area_override", None)
        if override is None:
            override = getattr(root, "work_area", None)
        if override is not None:
            work = normalize_work_area(override)
            work_source = "root_override"
        elif hasattr(root, "tk") and callable(getattr(root, "winfo_id", None)):
            work, work_source = _probe_work_area(screen)
        else:
            work = (0, 0, int(screen[0]), int(screen[1]))
            work_source = "screen_fallback"
        simulated = False
    else:
        work, work_source = _probe_work_area(screen)
        simulated = False
    dpi = get_dpi_ratio(root)
    eff = resolve_ui_scale(ui_scale, dpi)
    return {
        "schema": VIEWPORT_SCHEMA,
        "platform": sys.platform,
        "screen": [int(screen[0]), int(screen[1])],
        "screen_source": screen_source,
        "work_area": [int(v) for v in work],
        "work_area_source": work_source,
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


def plan_responsive(work_area, main_size=DESIGN_MAIN, ui_scale=UI_SCALE_DEFAULT, dpi_ratio=1.0,
                    chrome=MAIN_CHROME, margin=VIEW_MARGIN):
    """C2 响应式主窗计划（纯函数）：返回 dict：
    `viewport_class`, `compact`（工作区放不下设计主窗或有效缩放≠1 → 用滚动宿主折叠布局）, 
    `effective_scale`, `apply_tk_scaling`（eff≠1 时应用 Tk scaling）, `fit_main`（客户区）,
    `outer_size`（客户区+窗框估算）, `position`（主窗外框左上角，保证整窗外框尽量落在工作区留白内）,
    `work_area`, `design_main`。
    full 模式贴工作区左/上留白（把右侧空间留给独立面板）；compact 模式水平居中、顶部留白。
    """
    work = normalize_work_area(work_area)
    dw, dh = _as_int_pair(main_size, "main_size")
    m = _margin(margin)
    cw, ch = _chrome_dims(chrome)
    eff = resolve_ui_scale(ui_scale, dpi_ratio)
    cls = classify_viewport(work, design=(dw, dh), chrome=(cw, ch), margin=m)
    fit_w, fit_h = fit_main_size(work, design=(dw, dh), chrome=(cw, ch), margin=m)
    scaled = abs(eff - 1.0) > 1e-6
    compact = (cls == VIEW_COMPACT) or scaled
    l, t, ww, hh = work
    if cls == VIEW_COMPACT:
        x = l + max(m, (ww - (fit_w + cw)) // 2)
    else:
        x = l + m
    y = t + m
    return {
        "viewport_class": cls,
        "compact": bool(compact),
        "effective_scale": float(eff),
        "apply_tk_scaling": bool(scaled),
        "fit_main": (int(fit_w), int(fit_h)),
        "outer_size": (int(fit_w + cw), int(fit_h + ch)),
        "position": (int(x), int(y)),
        "work_area": tuple(int(v) for v in work),
        "design_main": (int(dw), int(dh)),
    }
