# -*- coding: utf-8 -*-
"""v34.0：宿主演示菜单（路线 A realscreen 的 MENU 页）纯状态模型。

诚实边界（与 m47_routea_manual_next.md §2.4 / m46 / fwmenu 同口径）：
  * 布局意象来自官方手册 印刷 p.19（PDF p.21）「Using the Menus」顶部菜单画面；
    条目文本用该页图可见的 6 项示例 + Image Capture Settings 子菜单的 4 项（p.21 两处截图）；
  * **真机菜单树/完整菜单表（PDF p.22–28）未解**：这里只有第一屏 Rec. Mode 的 6 个示例项和一个子菜单，
    不冒充完整菜单、不声称真机行为；P1 只接 Image Capture Settings 子菜单的 3 个宿主参数（+1 项 PEF 示例）；
  * 页面像素由宿主 PIL 画（realscreen.render_menu），不是固件像素；参数值是宿主示例/HostParams，不改固件。
"""

ROOT_LAYER = "root"
SUBMENU_LAYER = "image_capture"

# 手册 印刷 p.19（PDF p.21）顶部截图可见的 6 项（顺序按页图）。
ROOT_ITEMS = (
    {"id": "card", "label": "Memory Card Options", "value": "1"},
    {"id": "capture", "label": "Image Capture Settings", "submenu": "image_capture", "value": "RAW 24M"},
    {"id": "af_assist", "label": "AF Assist Light", "value": "ON"},
    {"id": "digital_filter", "label": "Digital Filter", "value": "OFF"},
    {"id": "hdr", "label": "HDR Capture", "value": "OFF"},
    {"id": "pixel_shift", "label": "Pixel Shift Resolution", "value": "OFF"},
)

# 手册 p.21「Image Capture Settings」子菜单的 4 项；前三项映射到现有 HostParams（宿主演示）。
SUBMENU_ITEMS = (
    {"id": "format", "label": "File Format", "host_key": "format"},
    {"id": "jpeg_pixels", "label": "JPEG Recorded Pixels", "host_key": "jpeg_pixels"},
    {"id": "jpeg_quality", "label": "JPEG Quality", "host_key": "jpeg_quality"},
    {"id": "raw_format", "label": "RAW File Format", "value": "PEF"},
)

# 根页其余条目仅示例展示：按 4WOK 给出提示，不假装进入子页。
NOTICE_ENTER_OTHER = "host demo (P1): this row is an example only; no subpage"
NOTICE_RAW_ONLY = "host demo (P1): RAW File Format is example-only (PEF)"


def root_values(host_params=None):
    """根页各行的当前显示值（字符串）。capture 跟 HostParams.format；hdr 跟 filter；其余示例。"""
    out = {it["id"]: it.get("value", "") for it in ROOT_ITEMS}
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


class HostMenuModel:
    """菜单两层状态（root ⇄ image_capture）；纯数据，不依赖 Tk/PIL/HostParams。"""

    def __init__(self, layer=ROOT_LAYER, root_index=0, sub_index=0):
        if layer not in (ROOT_LAYER, SUBMENU_LAYER):
            raise ValueError("未知菜单层: %r" % (layer,))
        self.layer = layer
        self.root_index = int(root_index) % len(ROOT_ITEMS)
        self.sub_index = int(sub_index) % len(SUBMENU_ITEMS)
        self.notice = ""

    def current_item(self):
        if self.layer == ROOT_LAYER:
            return ROOT_ITEMS[self.root_index]
        return SUBMENU_ITEMS[self.sub_index]

    def move(self, delta):
        """上下移动（循环）；清掉上一条提示。返回新选中下标。"""
        step = int(delta)
        if self.layer == ROOT_LAYER:
            self.root_index = (self.root_index + step) % len(ROOT_ITEMS)
            idx = self.root_index
        else:
            self.sub_index = (self.sub_index + step) % len(SUBMENU_ITEMS)
            idx = self.sub_index
        self.notice = ""
        return idx

    def enter(self):
        """4WOK。root：有子页→进入并返回 'submenu'；无子页→提示并返回 'notice'。
        submenu：确认当前项并返回 'confirm'，回到 root 页（值已在子页即时生效）。"""
        if self.layer == ROOT_LAYER:
            item = ROOT_ITEMS[self.root_index]
            if item.get("submenu") == SUBMENU_LAYER:
                self.layer = SUBMENU_LAYER
                self.sub_index = 0
                self.notice = ""
                return "submenu"
            self.notice = NOTICE_ENTER_OTHER
            return "notice"
        label = SUBMENU_ITEMS[self.sub_index]["label"]
        self.layer = ROOT_LAYER
        self.notice = "confirmed (host demo): %s" % label
        return "confirm"

    def back(self):
        """MENU。子页→取消/返回 root 并返回 'root'；root→退出并返回 'exit'。"""
        if self.layer != ROOT_LAYER:
            self.layer = ROOT_LAYER
            self.notice = ""
            return "root"
        return "exit"

    def adjust(self, host_params, delta):
        """子页 4WL(-1)/4WR(+1)：前三项 step HostParams；RAW 示例仅提示。返回是否改值。"""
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
