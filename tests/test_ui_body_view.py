# -*- coding: utf-8 -*-
"""v29.0：机身窗面视图纯逻辑（全部/正/背/顶；画布尺寸/按钮/caption）。"""

import pytest

from k3ii.ui.body_view import (BODY_FACE_CANVAS, BODY_FACE_LABELS, BODY_FACE_ORDER, BODY_FACE_TITLES,
                               body_window_title, face_button_text, face_caption, next_body_face, normalize_body_face)


def test_face_catalog_and_cycles():
    assert BODY_FACE_ORDER == ("all", "front", "back", "top")
    assert tuple(BODY_FACE_LABELS) == BODY_FACE_ORDER
    assert BODY_FACE_LABELS["all"] == "全部（正/背/顶）" and BODY_FACE_LABELS["front"] == "正面"
    assert BODY_FACE_LABELS["back"] == "背面" and BODY_FACE_LABELS["top"] == "顶面"
    for f in BODY_FACE_ORDER:
        w, h = BODY_FACE_CANVAS[f]
        assert w >= 300 and h >= 200 and w * h > 0
        assert face_button_text(f) == ("面：全部（点此切换）" if f == "all" else "面：%s（点此切换）" % BODY_FACE_LABELS[f])
        assert normalize_body_face(f) == f
    assert BODY_FACE_CANVAS["all"] == (640, 210)        # v24 三面尺寸不变
    assert BODY_FACE_CANVAS["front"] == BODY_FACE_CANVAS["back"] == (360, 210)
    assert BODY_FACE_CANVAS["top"] == (420, 210)
    assert next_body_face("all") == "front"
    assert next_body_face("front") == "back"
    assert next_body_face("back") == "top"
    assert next_body_face("top") == "all"
    assert next_body_face("all", -1) == "top"
    assert next_body_face("back", 2) == "all"
    assert next_body_face("front", 4) == "front"
    for bad in (None, "", "left", "ALL", 3):
        with pytest.raises(ValueError):
            normalize_body_face(bad)
        with pytest.raises(ValueError):
            next_body_face(bad)
        with pytest.raises(ValueError):
            face_button_text(bad)


def test_face_captions_and_all_equals_v24_caption():
    from k3ii.ui.panels import BodyPanel, body_window_caption
    assert BODY_FACE_TITLES["all"] == BodyPanel.TITLE == "PENTAX K-3 II · 机身窗（宿主示意 · 三面）"
    assert body_window_title("all") == BodyPanel.TITLE
    for f, lab in (("front", "正面"), ("back", "背面"), ("top", "顶面")):
        assert body_window_title(f) == "PENTAX K-3 II · 机身窗（宿主示意 · %s）" % lab
        assert "宿主示意" in body_window_title(f) and body_window_title(f) != BodyPanel.TITLE
    with pytest.raises(ValueError):
        body_window_title("bottom")
    for theme in ("dark", "studio"):
        assert face_caption(theme, "all") == body_window_caption(theme) == face_caption(theme)
        a = face_caption(theme, "all")
        assert "三面机身（正/背/顶）" in a and "主题 %s" % theme in a
        assert "宿主矢量示意（非贴图/非固件）" in a and "屏与肩屏为主窗镜像" in a
        fr = face_caption(theme, "front")
        assert "单面机身（正面）" in fr and "主题 %s" % theme in fr and "正面无屏/肩屏镜像" in fr
        assert "三面机身" not in fr and "（非固件像素）" in fr
        ba = face_caption(theme, "back")
        assert "单面机身（背面）" in ba and "背屏/EVF 为主窗镜像" in ba and "肩屏" not in ba
        to = face_caption(theme, "top")
        assert "单面机身（顶面）" in to and "肩屏为主窗镜像" in to and "背屏/EVF" not in to
        assert len({fr, ba, to, a}) == 4
    with pytest.raises(ValueError):
        face_caption("dark", "bottom")


def test_face_canvas_area_and_masks_sanity():
    # 单面画布与三面同高（210，窗口高度不增长→三面板右列仍可排），只收窄：正/背 360、顶 420。
    assert BODY_FACE_CANVAS["front"][0] < BODY_FACE_CANVAS["all"][0]
    assert BODY_FACE_CANVAS["front"][1] == BODY_FACE_CANVAS["all"][1] == 210
    assert BODY_FACE_CANVAS["back"][1] == 210 and BODY_FACE_CANVAS["top"][1] == 210
    assert BODY_FACE_CANVAS["top"][0] < BODY_FACE_CANVAS["all"][0]
    # 面名全不相同、标签全不相同
    assert len(set(BODY_FACE_LABELS.values())) == 4
    assert len({face_button_text(f) for f in BODY_FACE_ORDER}) == 4
