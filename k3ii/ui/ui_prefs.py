# -*- coding: utf-8 -*-
"""v28.0 宿主窗口偏好（纯逻辑：JSON 校验/读写；无 Tk、不碰模拟器）。

只保存**宿主 UI 状态**：ui_theme（4 套宿主配色之一）、body_theme（body 主题 dark/studio）、
body_face（机身窗显示面 all/front/back/top）、auto_arrange（自动整理开关）、positions（记住的窗口屏幕坐标）、三面板 open 状态、float 的 pinned/scale。**不保存**固件/镜像/检查点/宿主参数/屏幕像素。
文件损坏/未知主题/字段类型错 → 回退默认并返回 warnings，不崩溃；写入用临时文件 + os.replace 原子替换。
"""

import json
import os
import pathlib

from .body_view import BODY_FACE_ORDER, normalize_body_face
from .ui_theme import DEFAULT_UI_THEME, UI_THEMES, normalize_ui_theme

PREFS_VERSION = 1
BODY_THEMES = ("dark", "studio")      # 与 k3ii.ui.body.theme_names() 同步（测试守卫）
PANEL_IDS = ("float", "body", "controls")


def default_prefs():
    """默认偏好：origin 暗金 + body dark + 三面板全关 + float 1× 未置顶。"""
    return {
        "version": PREFS_VERSION,
        "ui_theme": DEFAULT_UI_THEME,
        "body_theme": "dark",
        "body_face": "all",
        "auto_arrange": True,
        "positions": {},
        "panels": {
            "float": {"open": False, "pinned": False, "scale": 1},
            "body": {"open": False},
            "controls": {"open": False},
        },
    }


def sanitize_prefs(raw, body_themes=BODY_THEMES):
    """校验任意 JSON 值→(规范 prefs 副本, warnings)。未知/非法字段回退默认，绝不抛异常。"""
    warnings = []
    out = default_prefs()
    if not isinstance(raw, dict):
        warnings.append("偏好顶层不是 JSON 对象，使用默认值")
        return out, warnings
    if "version" in raw:
        ver = raw.get("version")
        if isinstance(ver, bool) or not isinstance(ver, int) or ver != PREFS_VERSION:
            warnings.append("不支持的偏好 version=%r（期望 %d），使用默认值" % (ver, PREFS_VERSION))
            return out, warnings
    if "ui_theme" in raw:
        try:
            out["ui_theme"] = normalize_ui_theme(raw.get("ui_theme"))
        except Exception:
            warnings.append("未知 ui_theme=%r，回退 %s" % (raw.get("ui_theme"), DEFAULT_UI_THEME))
    if "body_theme" in raw:
        b = raw.get("body_theme")
        if isinstance(b, str) and b in body_themes:
            out["body_theme"] = b
        else:
            warnings.append("未知 body_theme=%r，回退 dark" % (b,))
    if "body_face" in raw:
        try:
            out["body_face"] = normalize_body_face(raw.get("body_face"))
        except Exception:
            warnings.append("未知 body_face=%r，回退 all" % (raw.get("body_face"),))
    if "auto_arrange" in raw:
        if isinstance(raw.get("auto_arrange"), bool):
            out["auto_arrange"] = raw["auto_arrange"]
        else:
            warnings.append("auto_arrange 非布尔（%r），回退 True" % (raw.get("auto_arrange"),))
    if "positions" in raw:
        pos_raw = raw.get("positions")
        if not isinstance(pos_raw, dict):
            warnings.append("positions 不是对象，忽略")
        else:
            pos_out = {}
            for pid in PANEL_IDS:
                if pid not in pos_raw:
                    continue
                v = pos_raw.get(pid)
                ok = (isinstance(v, (list, tuple)) and len(v) == 2 and
                      all(isinstance(n, int) and not isinstance(n, bool) and -100000 <= n <= 100000 for n in v))
                if ok:
                    pos_out[pid] = [int(v[0]), int(v[1])]
                else:
                    warnings.append("positions.%s 非法（需 [x,y] 整数 ±100000），忽略" % pid)
            out["positions"] = pos_out
    panels_raw = raw.get("panels", {})
    if not isinstance(panels_raw, dict):
        warnings.append("panels 不是对象，忽略面板状态")
        panels_raw = {}
    for pid in PANEL_IDS:
        if pid not in panels_raw:
            continue
        pr = panels_raw.get(pid)
        if not isinstance(pr, dict):
            warnings.append("panels.%s 不是对象，忽略" % pid)
            continue
        if "open" in pr:
            if isinstance(pr["open"], bool):
                out["panels"][pid]["open"] = pr["open"]
            else:
                warnings.append("panels.%s.open 非布尔，忽略" % pid)
        if pid == "float":
            if "pinned" in pr:
                if isinstance(pr["pinned"], bool):
                    out["panels"]["float"]["pinned"] = pr["pinned"]
                else:
                    warnings.append("panels.float.pinned 非布尔，忽略")
            if "scale" in pr:
                sc = pr["scale"]
                if isinstance(sc, int) and not isinstance(sc, bool) and sc in (1, 2):
                    out["panels"]["float"]["scale"] = sc
                else:
                    warnings.append("panels.float.scale 非法（%r），回退 1" % (sc,))
    return out, warnings


def prefs_to_layout_kwargs(prefs):
    """从规范 prefs 生成 WindowLayout 构造参数：opened/pinned dict，scales 仅非 1 的 float。"""
    clean, _w = sanitize_prefs(prefs)
    pan = clean["panels"]
    opened = {k: True for k in PANEL_IDS if pan[k]["open"]}
    pinned = {k: True for k in PANEL_IDS if pan[k].get("pinned")}
    scales = {}
    if pan["float"]["scale"] != 1:
        scales["float"] = pan["float"]["scale"]
    return {"opened": opened, "pinned": pinned, "scales": scales}


def load_prefs(path, body_themes=BODY_THEMES):
    """读偏好文件→(prefs, warnings, loaded)。path 空/文件不存在→默认, [], False；坏 JSON→默认, [警告], False。"""
    if path is None or str(path).strip() == "":
        return default_prefs(), [], False
    p = pathlib.Path(path)
    try:
        if not p.exists():
            return default_prefs(), [], False
        raw = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return default_prefs(), ["读取偏好失败：%s" % exc], False
    prefs, warnings = sanitize_prefs(raw, body_themes=body_themes)
    return prefs, warnings, True


def save_prefs(path, prefs, body_themes=BODY_THEMES):
    """原子写偏好（UTF-8，先写 <name>.tmp 再 os.replace）；返回 (ok, warnings)；失败不抛异常、清理 tmp。"""
    if path is None or str(path).strip() == "":
        return False, ["未提供偏好文件路径"]
    p = pathlib.Path(path)
    clean, warnings = sanitize_prefs(prefs, body_themes=body_themes)
    tmp = p.with_name(p.name + ".tmp")
    try:
        if p.parent and not p.parent.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(clean, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        tmp.write_text(data, encoding="utf-8")
        os.replace(str(tmp), str(p))
        return True, warnings
    except Exception as exc:
        try:
            tmp.unlink()
        except Exception:
            pass
        return False, warnings + ["写入偏好失败：%s" % exc]
