# -*- coding: utf-8 -*-
"""v26.0 宿主界面配色主题（GFX 对标窗口显示：UI palette themes；纯数据/纯函数 + Tk 遍历重着色）。

范围：只改**宿主 Tk 窗口**的配色（背景/面板/文字/强调色/表盘/控件）；不改 PIL 示意屏/宿主镜像像素、
不改固件/镜像/检查点，不做图像后处理。默认 `origin` 的像素输出（PIL 渲染）逐字节不变。

5 套宿主配色：origin（暗金，默认外观）/ daylight（暖纸浅色）/ nordic（冷雾浅色）/ midnight（深蓝青）/ forest（森绿暗色，v33）。
palette 以 origin 里的颜色字面量为键：`_c(origin_hex)` 取当前主题对应色；切换时遍历 Tk 树按旧→新
映射重着色（含 Canvas 图元 fill/outline），body 矢量画布保留身体主题（标 `_ui_theme_skip`）。
"""

ORIGIN_TOKENS = {
    "bg": "#141414", "canvas_deep": "#000000", "dial_bg": "#101010", "ink": "#111111",
    "dial_inner": "#181818", "dial_hub": "#222222", "raised": "#262626", "edge": "#333333",
    "edge2": "#555555", "line": "#777777", "muted": "#888888", "hint": "#8a8a8a",
    "dim": "#aaaaaa", "soft": "#bbbbbb", "status": "#cccccc", "fg_soft": "#cfcfcf",
    "shoulder": "#d8e8d8", "fg": "#dddddd", "help": "#e0e0e0", "ink_soft": "#e6e6e6",
    "warn": "#ff8080", "accent": "#ffd27f", "fg_hi": "#ffffff",
}

PALETTES = {
    "origin": dict(ORIGIN_TOKENS),
    "daylight": {
        "bg": "#f2ede2", "canvas_deep": "#e7dfcf", "dial_bg": "#fbf7ee", "ink": "#2a2118",
        "dial_inner": "#fffdf8", "dial_hub": "#e8dfcf", "raised": "#e9e1d2", "edge": "#b9ad99",
        "edge2": "#9c8f79", "line": "#8a7d68", "muted": "#6f665a", "hint": "#7c7367",
        "dim": "#5f574d", "soft": "#50493f", "status": "#3d372f", "fg_soft": "#35302a",
        "shoulder": "#2f5d3a", "fg": "#2b2722", "help": "#241f1a", "ink_soft": "#3a332b",
        "warn": "#b42318", "accent": "#bf4e12", "fg_hi": "#1c1915",
    },
    "nordic": {
        "bg": "#e8eef4", "canvas_deep": "#dde6ef", "dial_bg": "#f7fafc", "ink": "#17222d",
        "dial_inner": "#f1f6fa", "dial_hub": "#d7e2ec", "raised": "#dbe5ee", "edge": "#afc0d0",
        "edge2": "#8ea5ba", "line": "#7089a0", "muted": "#5f7488", "hint": "#687d91",
        "dim": "#45596b", "soft": "#374a5b", "status": "#243544", "fg_soft": "#1f2f3d",
        "shoulder": "#2f5d3a", "fg": "#1c2b38", "help": "#182530", "ink_soft": "#263746",
        "warn": "#b42318", "accent": "#1f6fb2", "fg_hi": "#10202d",
    },
    "midnight": {
        "bg": "#0b1220", "canvas_deep": "#060b14", "dial_bg": "#0a1322", "ink": "#071019",
        "dial_inner": "#0f1c30", "dial_hub": "#16273f", "raised": "#142238", "edge": "#243a56",
        "edge2": "#34516f", "line": "#4a6a88", "muted": "#7f9ab3", "hint": "#738fa8",
        "dim": "#9db4c8", "soft": "#b7c9d9", "status": "#c6d6e4", "fg_soft": "#d0dde9",
        "shoulder": "#9fdcc0", "fg": "#dbe7f3", "help": "#e2edf7", "ink_soft": "#eaf3fc",
        "warn": "#ff7b7b", "accent": "#5bc8e8", "fg_hi": "#f4faff",
    },
    "forest": {
        "bg": "#0e1712", "canvas_deep": "#050b08", "dial_bg": "#0b1510", "ink": "#08120d",
        "dial_inner": "#142119", "dial_hub": "#1b2a20", "raised": "#1e2d24", "edge": "#2c4134",
        "edge2": "#3f5a48", "line": "#56735f", "muted": "#7d9c84", "hint": "#86a28e",
        "dim": "#a3bfa9", "soft": "#b9d0bf", "status": "#c7dccb", "fg_soft": "#d2e4d5",
        "shoulder": "#b8e8b0", "fg": "#dbe9dd", "help": "#e1efe3", "ink_soft": "#e8f4ea",
        "warn": "#ff8b82", "accent": "#7ad39a", "fg_hi": "#f3fff5",
    },
}

UI_THEMES = ("origin", "daylight", "nordic", "midnight", "forest")
UI_THEME_LABELS = {
    "origin": "origin 暗金（默认）",
    "daylight": "daylight 暖纸浅色",
    "nordic": "nordic 冷雾浅色",
    "midnight": "midnight 深蓝青",
    "forest": "forest 森绿暗色",
}
DEFAULT_UI_THEME = "origin"


def normalize_ui_theme(name):
    """主题名归一（小写/去空白）；未知 ValueError（不猜）。"""
    key = str(name if name is not None else DEFAULT_UI_THEME).strip().lower()
    if key in PALETTES:
        return key
    raise ValueError("未知 UI 主题: %r（可用: %s）" % (name, ", ".join(UI_THEMES)))


def palette_for(theme):
    """取主题 token→hex 副本。"""
    return dict(PALETTES[normalize_ui_theme(theme)])


def ui_theme_label(theme):
    return UI_THEME_LABELS[normalize_ui_theme(theme)]


def next_ui_theme(current, step=1):
    """按 UI_THEMES 顺序环绕下一个/上一个主题。"""
    i = UI_THEMES.index(normalize_ui_theme(current))
    return UI_THEMES[(i + int(step)) % len(UI_THEMES)]


def theme_color_map(old_theme=DEFAULT_UI_THEME, new_theme=DEFAULT_UI_THEME):
    """旧主题 hex→新主题 hex 的映射（小写键值）；用于遍历重着色。"""
    old = palette_for(old_theme); new = palette_for(new_theme)
    out = {}
    for tok, oldhex in old.items():
        out.setdefault(oldhex.lower(), new[tok].lower())
    return out


def remap_color(value, mapping):
    """纯映射：颜色字符串（大小写不敏感）在 mapping 中则替换；其它原样返回。"""
    if not isinstance(value, str):
        return value
    return mapping.get(value.strip().lower(), value)


def _widget_theme_options():
    return ("bg", "fg", "activebackground", "activeforeground", "highlightbackground",
            "highlightcolor", "disabledforeground", "selectbackground", "selectforeground",
            "insertbackground")


def remap_widget_tree(widget, mapping):
    """递归按 mapping 重着色 Tk 组件树（含 Canvas 图元 fill/outline；image 图元不动）。
    返回修改的选项/图元数；标记 `_ui_theme_skip=True` 的组件整棵跳过（如 body 画布）。"""
    if getattr(widget, "_ui_theme_skip", False):
        return 0
    changed = 0
    for option in _widget_theme_options():
        try:
            cur = widget.cget(option)
        except Exception:
            continue
        if not isinstance(cur, str):
            continue
        new = mapping.get(cur.strip().lower())
        if new is not None and new != cur.strip().lower():
            try:
                widget.configure(**{option: new})
                changed += 1
            except Exception:
                pass
    try:
        import tkinter as tk
        if isinstance(widget, tk.Canvas):
            for item in widget.find_all():
                try:
                    itype = widget.type(item)
                except Exception:
                    continue
                if itype == "image":
                    continue
                for option in ("fill", "outline"):
                    try:
                        cur = widget.itemcget(item, option)
                    except Exception:
                        continue
                    new = mapping.get(str(cur).strip().lower())
                    if new is not None and new != str(cur).strip().lower():
                        try:
                            widget.itemconfigure(item, **{option: new})
                            changed += 1
                        except Exception:
                            pass
    except Exception:
        pass
    try:
        kids = widget.winfo_children()
    except Exception:
        kids = []
    for child in kids:
        try:
            changed += remap_widget_tree(child, mapping)
        except Exception:
            pass
    return changed


def apply_ttk_style(root, theme):
    """把 ttk 的 Notebook/Tab 配色对齐到当前 UI 主题（clam 主题支持自定义颜色；无 ttk 时安全 no-op）。"""
    try:
        from tkinter import ttk
        pal = palette_for(theme)
        style = ttk.Style(root)
        if "clam" in style.theme_names():
            try:
                style.theme_use("clam")
            except Exception:
                pass
        style.configure("TNotebook", background=pal["bg"], borderwidth=0, tabmargins=(4, 4, 4, 0))
        style.configure("TNotebook.Tab", background=pal["raised"], foreground=pal["fg"],
                        padding=(7, 3), borderwidth=1)
        style.map("TNotebook.Tab",
                  background=[("selected", pal["accent"]), ("active", pal["edge"])],
                  foreground=[("selected", pal["ink"]), ("active", pal["fg_hi"])])
        return True
    except Exception:
        return False


def apply_ui_theme_tree(root, old_theme=DEFAULT_UI_THEME, new_theme=DEFAULT_UI_THEME, ttk_style=True):
    """对整棵 Tk 树从 old_theme 重着色到 new_theme（含根背景 + Canvas 图元；ttk 样式可选）。返回修改计数。"""
    mapping = theme_color_map(old_theme, new_theme)
    changed = 0
    if mapping:
        try:
            changed = remap_widget_tree(root, mapping)
        except Exception:
            changed = 0
    try:
        root.configure(bg=palette_for(new_theme)["bg"])
    except Exception:
        pass
    if ttk_style:
        apply_ttk_style(root, new_theme)
    return changed
