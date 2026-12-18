# -*- coding: utf-8 -*-
"""v23.0 宿主参数目录（16 项，5 组；纯 Python，不碰固件/模拟器状态）。

用途：给 `run_ui.py --realscreen` 窗口的『虚拟前/后拨轮』『参数调节（宿主演示）』台提供 16 个可步进
的示意参数，使 Status Screen 与 Live View HUD 的宿主示意随拨轮/参数台即时重绘。

诚实边界：
  * 这些不是从固件/机器读出的拍摄参数，也不是真机可写的设置；只改本窗口重画时使用的示意值。
  * 未调整前，各屏仍显示各自手册示例（Status 1/4000、F5.6、12800、+1.0；Live View 1/2000、F2.8、1600、+1.7EV），
    因此默认渲染逐字节不变；调整某参数后，该参数作为 override 同时用于 Status / Live View（格式随屏换算）；
    「恢复手册示例」清空全部 override。
  * 16 项：曝光 5（exposure_mode/shutter/aperture/iso/ev）、测光·对焦 2（metering/focus）、
    色彩·效果 4（wb/wb_fine/custom_image/filter）、画质 3（format/jpeg_pixels/jpeg_quality）、
    驱动·闪光 2（drive_mode/flash_mode）。值名来自 K-3 II 手册的菜单文字（见 docs/计划 v23.0 §3）。
  * 只有 Status / Live View HUD / Info selection 底层随动；Control Panel、Playback 仍是各自手册示例。
"""

# (group_id, group_label, key 元组) —— 顺序也是参数台 tab / 参数表的顺序
PARAM_GROUPS = (
    ("exposure", "曝光", ("exposure_mode", "shutter", "aperture", "iso", "ev")),
    ("metering_focus", "测光·对焦", ("metering", "focus")),
    ("color", "色彩·效果", ("wb", "wb_fine", "custom_image", "filter")),
    ("quality", "画质", ("format", "jpeg_pixels", "jpeg_quality")),
    ("drive_flash", "驱动·闪光", ("drive_mode", "flash_mode")),
)

PARAM_ORDER = tuple(k for _gid, _glabel, _keys in PARAM_GROUPS for k in _keys)   # 16
GROUP_OF = {k: gid for gid, _label, keys in PARAM_GROUPS for k in keys}
GROUP_LABELS = {gid: label for gid, label, _keys in PARAM_GROUPS}

# 每项：label=参数台中文标签；values=步进档位（键值也是屏幕/参数台显示值）；default=手册示例值
PARAM_SPECS = {
    "exposure_mode": {
        "label": "曝光模式",
        "values": ("P", "Sv", "Tv", "Av", "TAv", "M", "B", "X"),
        "default": "P",
    },
    "shutter": {
        "label": "快门速度",
        "values": ("1/8000", "1/4000", "1/2000", "1/1000", "1/500", "1/250", "1/125",
                   "1/60", "1/30", "1/15", "1/8", "1/4", "1/2", "1\""),
        "default": "1/4000",
    },
    "aperture": {
        "label": "光圈",
        "values": ("F 2.8", "F 4.0", "F 5.6", "F 8.0", "F 11", "F 16", "F 22"),
        "default": "F 5.6",
    },
    "iso": {
        "label": "ISO",
        "values": ("100", "200", "400", "800", "1600", "3200", "6400", "12800", "25600"),
        "default": "12800",
    },
    "ev": {
        "label": "曝光补偿",
        "values": ("-3.0", "-2.5", "-2.0", "-1.5", "-1.0", "-0.5", "±0.0",
                   "+0.5", "+1.0", "+1.5", "+2.0", "+2.5", "+3.0"),
        "default": "+1.0",
    },
    "metering": {
        "label": "测光方式",
        "values": ("MULTI", "CENTER", "SPOT"),
        "default": "SPOT",
    },
    "focus": {
        "label": "对焦方式",
        "values": ("AF.S", "AF.C", "MF"),
        "default": "AF.S",
    },
    "wb": {
        "label": "白平衡",
        "values": ("AWB", "MAWB", "DAYLIGHT", "SHADE", "CLOUDY", "FL-DAY", "FL-WHITE",
                   "FL-COOL", "FL-WARM", "TUNGSTEN", "FLASH", "CTE", "MWB1", "MWB2",
                   "MWB3", "CT1", "CT2", "CT3"),
        "default": "AWB",
    },
    "wb_fine": {
        "label": "白平衡微调",
        "values": ("WB ±0", "WB G1 A1", "WB G2 A2", "WB G3 A3",
                   "WB M1 B1", "WB M2 B2", "WB M3 B3"),
        "default": "WB G1 A1",
    },
    "custom_image": {
        "label": "自定义影像",
        "values": ("BRIGHT", "NATURAL", "PORTRAIT", "LANDSCAPE", "VIBRANT", "RADIANT",
                   "MUTED", "BLEACH", "REVERSAL", "MONO", "CROSS"),
        "default": "BRIGHT",
    },
    "filter": {
        "label": "数字滤镜/HDR",
        "values": ("HDR AUTO", "HDR 1", "HDR 2", "HDR 3", "OFF"),
        "default": "HDR AUTO",
    },
    "format": {
        "label": "文件格式",
        "values": ("RAW", "JPEG", "RAW+"),
        "default": "RAW",
    },
    "jpeg_pixels": {
        "label": "JPEG 像素",
        "values": ("24M", "14M", "6M", "2M"),
        "default": "24M",
    },
    "jpeg_quality": {
        "label": "JPEG 品质",
        "values": ("BEST", "BETTER", "GOOD"),
        "default": "BEST",
    },
    "drive_mode": {
        "label": "驱动模式",
        "values": ("SINGLE", "CONT-H", "CONT-M", "CONT-L", "TIMER12", "TIMER2",
                   "REMOTE", "BRACKET", "MLU", "MULTI", "INTERVAL"),
        "default": "SINGLE",
    },
    "flash_mode": {
        "label": "闪光模式",
        "values": ("AUTO", "AUTO-R", "ON", "ON-R", "SLOW", "SLOW-R"),
        "default": "AUTO",
    },
}

assert tuple(PARAM_SPECS) == PARAM_ORDER, "PARAM_SPECS 顺序必须与 PARAM_ORDER 一致"

# Live View 有文本字段、且值可直接共用的键（还要做格式换算的见 HostParams.liveview_overrides）
LIVEVIEW_SHARED = ("exposure_mode", "wb", "filter", "format")
# liveview_overrides 的实际键顺序（由两项常量派生；曝光族在前，再 SHARED 的 wb/filter/format；避免漂移）
LIVEVIEW_MEASURED = ("shutter", "aperture", "iso", "ev")
LIVEVIEW_OVERRIDE_ORDER = (("exposure_mode",) + LIVEVIEW_MEASURED
                           + tuple(k for k in LIVEVIEW_SHARED if k != "exposure_mode"))

# v27.0：Control Panel 宿主联动 keys（只覆盖对应手册示例格；未改动→无 override，默认渲染逐字节不变）
PANEL_HOST_KEYS = ("exposure_mode", "focus", "filter", "format", "jpeg_pixels", "jpeg_quality")

# Status 上没有独立文本字段的 7 项：值 changed 时在状态屏顶栏空区画一行 host 注记（默认不画 → 字节不变）
STATUS_NOTE_FIELDS = (("custom_image", "CUSTOM"), ("filter", "FILTER"),
                        ("format", "FORMAT"), ("jpeg_pixels", "PIXELS"),
                        ("jpeg_quality", "QUALITY"), ("drive_mode", "DRIVE"),
                        ("flash_mode", "FLASH"))


class HostParams:
    """可步进的宿主参数目录（16 项）；未改动的键无 override（保持各屏幕手册示例）。"""
    def __init__(self):
        self._index = {k: PARAM_SPECS[k]["values"].index(PARAM_SPECS[k]["default"]) for k in PARAM_ORDER}

    def index(self, key):
        return self._index[key]

    def value(self, key):
        return PARAM_SPECS[key]["values"][self._index[key]]

    def count(self, key):
        return len(PARAM_SPECS[key]["values"])

    def is_changed(self, key):
        spec = PARAM_SPECS[key]
        return spec["values"][self._index[key]] != spec["default"]

    def changed_keys(self):
        return tuple(k for k in PARAM_ORDER if self.is_changed(k))

    def step(self, key, delta):
        """步进 delta（-1/+1）；到端点不变时返回 False。"""
        if key not in PARAM_SPECS:
            raise KeyError(key)
        vals = PARAM_SPECS[key]["values"]
        old = self._index[key]
        new = max(0, min(len(vals) - 1, old + int(delta)))
        if new == old:
            return False
        self._index[key] = new
        return True

    def set_value(self, key, value):
        """把参数直接设为 values 之一（控制窗模式拨盘/对焦按钮用）。

        未知 key → KeyError；非法值 → ValueError；已是该值 → False。只改宿主示意值。
        """
        if key not in PARAM_SPECS:
            raise KeyError(key)
        vals = PARAM_SPECS[key]["values"]
        v = str(value)
        if v not in vals:
            raise ValueError("非法值 %r（%s 可选 %r）" % (value, key, vals))
        idx = vals.index(v)
        if idx == self._index[key]:
            return False
        self._index[key] = idx
        return True

    def reset_key(self, key):
        """把一个参数恢复为手册示例默认；返回是否确有点变化。"""
        if key not in PARAM_SPECS:
            raise KeyError(key)
        d = PARAM_SPECS[key]["values"].index(PARAM_SPECS[key]["default"])
        if self._index[key] == d:
            return False
        self._index[key] = d
        return True

    def reset(self):
        for k in PARAM_ORDER:
            self._index[k] = PARAM_SPECS[k]["values"].index(PARAM_SPECS[k]["default"])

    def status_values(self):
        """完整 Status 参数（16 项；未调整时 = 各 PARAM_SPECS default）。"""
        return {k: self.value(k) for k in PARAM_ORDER}

    def liveview_overrides(self):
        """只含已调整且 Live View 有文本字段的参数；光圈去空格、EV 加 EV 后缀。"""
        out = {}
        for k in LIVEVIEW_OVERRIDE_ORDER:
            if not self.is_changed(k):
                continue
            v = self.value(k)
            if k == "aperture":
                v = v.replace(" ", "")
            elif k == "ev":
                v = v + "EV"
            out[k] = v
        return out

    def panel_overrides(self):
        """v27.0：Control Panel 联动覆盖（只含 changed 键）；{} → 面板保持手册示例（默认渲染逐字节不变）。"""
        return {k: self.value(k) for k in PANEL_HOST_KEYS if self.is_changed(k)}

    def rows(self):
        """给 Tk 参数台的行（顺序 PARAM_ORDER）：key/label/value/group/changed/can_prev/can_next/index/count。"""
        out = []
        for k in PARAM_ORDER:
            i = self._index[k]
            spec = PARAM_SPECS[k]
            out.append({"key": k, "label": spec["label"], "value": spec["values"][i],
                        "group": GROUP_OF[k], "changed": self.is_changed(k),
                        "can_prev": i > 0, "can_next": i < len(spec["values"]) - 1,
                        "index": i, "count": len(spec["values"])})
        return tuple(out)

    def group_rows(self):
        """给参数台 tab 用的分组行：((group_id, group_label, rows_tuple), ...)。"""
        by_key = {r["key"]: r for r in self.rows()}
        return tuple((gid, glabel, tuple(by_key[k] for k in keys)) for gid, glabel, keys in PARAM_GROUPS)
