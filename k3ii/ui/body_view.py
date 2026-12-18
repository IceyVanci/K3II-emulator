# -*- coding: utf-8 -*-
"""v29.0 机身窗面视图（纯逻辑）：全部三面 / 正面 / 背面 / 顶面。

GFX 六面机身是它的资产；本机只做已有三面矢量（正/背/顶）的**单面查看**（不是六面、不是贴图）。
单面时画布尺寸与 caption 不同；背屏/EVF 镜像仅背面有，肩屏仅顶面/全部有。
"""

BODY_FACE_ORDER = ("all", "front", "back", "top")
BODY_FACE_LABELS = {"all": "全部（正/背/顶）", "front": "正面", "back": "背面", "top": "顶面"}
BODY_FACE_BUTTON_TEXT = {"all": "面：全部（点此切换）", "front": "面：正面（点此切换）",
                         "back": "面：背面（点此切换）", "top": "面：顶面（点此切换）"}
BODY_FACE_TITLES = {"all": "PENTAX K-3 II · 机身窗（宿主示意 · 三面）",
                    "front": "PENTAX K-3 II · 机身窗（宿主示意 · 正面）",
                    "back": "PENTAX K-3 II · 机身窗（宿主示意 · 背面）",
                    "top": "PENTAX K-3 II · 机身窗（宿主示意 · 顶面）"}
BODY_FACE_CANVAS = {"all": (640, 210), "front": (360, 210), "back": (360, 210), "top": (420, 210)}


def normalize_body_face(value):
    """面名必须 ∈ BODY_FACE_ORDER；否则 ValueError（prefs 用）。"""
    if value in BODY_FACE_ORDER:
        return value
    raise ValueError("未知机身面: %r（可用: %s）" % (value, ", ".join(BODY_FACE_ORDER)))


def next_body_face(current, step=1):
    """按 BODY_FACE_ORDER 环绕全部→正→背→顶→全部。"""
    i = BODY_FACE_ORDER.index(normalize_body_face(current))
    return BODY_FACE_ORDER[(i + int(step)) % len(BODY_FACE_ORDER)]


def body_window_title(face):
    """v33：机身窗标题随显示面（all 保持 v24 的『三面』原文）。"""
    return BODY_FACE_TITLES[normalize_body_face(face)]


def face_button_text(face):
    return BODY_FACE_BUTTON_TEXT[normalize_body_face(face)]


def face_caption(theme, face="all"):
    """机身窗 caption：全部时 v24 原文；单面时注明无/有屏与肩屏镜像。"""
    f = normalize_body_face(face)
    if f == "all":
        return ("三面机身（正/背/顶）· 主题 %s · 宿主矢量示意（非贴图/非固件）；"
                "屏与肩屏为主窗镜像（非固件像素）") % str(theme)
    if f == "front":
        return ("单面机身（正面）· 主题 %s · 宿主矢量示意（非贴图/非固件）；"
                "正面无屏/肩屏镜像（非固件像素）") % str(theme)
    if f == "back":
        return ("单面机身（背面）· 主题 %s · 宿主矢量示意（非贴图/非固件）；"
                "背屏/EVF 为主窗镜像（非固件像素）") % str(theme)
    return ("单面机身（顶面）· 主题 %s · 宿主矢量示意（非贴图/非固件）；"
            "肩屏为主窗镜像（非固件像素）") % str(theme)
