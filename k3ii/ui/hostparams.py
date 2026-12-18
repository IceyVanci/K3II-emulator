# -*- coding: utf-8 -*-
"""v22.0 宿主参数演示（纯 Python，不碰固件/模拟器状态）。

用途：给 `run_ui.py --realscreen` 窗口的「参数调节（宿主演示）」台提供可步进的曝光参数，
使 Status Screen 与 Live View HUD 的宿主示意随 -/+ 即时重绘。

诚实边界：
  * 这些不是从固件/机器读出的拍摄参数，也不是真机可写的设置；只改本窗口重画时使用的示意值。
  * 未调整前，各屏仍显示各自手册示例（Status 1/4000、F5.6、12800、+1.0；Live View 1/2000、F2.8、1600、+1.7EV），
    因此默认渲染逐字节不变；调整某参数后，该参数作为 override 同时用于 Status / Live View（格式随屏换算）；
    「恢复手册示例」清空全部 override。
  * 只支持曝光三要素 + 曝光补偿；其它字段（白平衡、驱动、对焦模式、卡容量等）仍是手册示例。
"""

PARAM_ORDER = ("shutter", "aperture", "iso", "ev")

PARAM_SPECS = {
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
}


class HostParams:
    """可步进的宿主曝光参数；未改动的键无 override（保持各屏幕手册示例）。"""
    def __init__(self):
        self._index = {k: PARAM_SPECS[k]["values"].index(PARAM_SPECS[k]["default"]) for k in PARAM_ORDER}

    def index(self, key):
        return self._index[key]

    def value(self, key):
        return PARAM_SPECS[key]["values"][self._index[key]]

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

    def reset(self):
        for k in PARAM_ORDER:
            self._index[k] = PARAM_SPECS[k]["values"].index(PARAM_SPECS[k]["default"])

    def status_values(self):
        """完整 Status 参数（未调整时 = STANDBY_EXAMPLE 的四个值）。"""
        return {k: self.value(k) for k in PARAM_ORDER}

    def liveview_overrides(self):
        """只含已调整参数的 Live View HUD 覆盖：光圈去空格（F 5.6→F5.6）、EV 加 EV 后缀。"""
        out = {}
        if self.is_changed("shutter"):
            out["shutter"] = self.value("shutter")
        if self.is_changed("aperture"):
            out["aperture"] = self.value("aperture").replace(" ", "")
        if self.is_changed("iso"):
            out["iso"] = self.value("iso")
        if self.is_changed("ev"):
            out["ev"] = self.value("ev") + "EV"
        return out

    def rows(self):
        """给 Tk 参数台的行（顺序 PARAM_ORDER）：label/value/changed/can_prev/can_next。"""
        out = []
        for k in PARAM_ORDER:
            i = self._index[k]
            spec = PARAM_SPECS[k]
            out.append({"key": k, "label": spec["label"], "value": spec["values"][i],
                        "changed": self.is_changed(k), "can_prev": i > 0,
                        "can_next": i < len(spec["values"]) - 1})
        return tuple(out)
