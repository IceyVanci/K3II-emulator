# -*- coding: utf-8 -*-
"""v27.0：Control Panel 宿主联动（changed 的 host 参数覆盖对应格；默认逐字节不变）。"""

import hashlib

from PIL import Image

from k3ii.ui import realscreen as R
from k3ii.ui.hostparams import HostParams, PANEL_HOST_KEYS


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_panel_overrides_catalog_and_caption_helpers():
    hp = HostParams()
    assert PANEL_HOST_KEYS == ("exposure_mode", "focus", "filter", "format", "jpeg_pixels", "jpeg_quality")
    assert hp.panel_overrides() == {}
    assert hp.set_value("exposure_mode", "Tv") and hp.set_value("filter", "HDR 2")
    assert hp.set_value("format", "RAW+") and hp.set_value("focus", "MF")
    ov = hp.panel_overrides()
    assert ov == {"exposure_mode": "Tv", "filter": "HDR 2", "format": "RAW+", "focus": "MF"}
    assert list(ov) == ["exposure_mode", "focus", "filter", "format"]
    # 只含 PANEL_HOST_KEYS 里 changed 的；其它参数改变不影响 panel_overrides。
    hp.set_value("iso", "3200") and hp.set_value("wb", "CLOUDY") and hp.set_value("drive_mode", "CONT-H")
    assert hp.panel_overrides() == ov
    hp.reset_key("focus")
    assert hp.panel_overrides() == {"exposure_mode": "Tv", "filter": "HDR 2", "format": "RAW+"}
    # 变体→字段映射
    full = {"exposure_mode": "Tv", "focus": "MF", "filter": "HDR 1", "format": "RAW+"}
    assert R.panel_host_fields("A", full) == {"focus": 16, "format": 19, "filter": 9}
    assert R.panel_host_fields("LV", full) == {"format": 19, "filter": 9}
    assert R.panel_host_fields("C", full) == {"exposure_mode": 23, "filter": 9}
    assert R.panel_host_fields("A", {}) == {} and R.panel_host_fields("X", full) == {}
    assert R.panel_host_fields("A", {"iso": "800"}) == {}
    assert R.panel_host_fields("LV", {"focus": "MF"}) == {}
    # caption：无覆盖原样；有覆盖追加『宿主改值格：…』（仅列该变体实际覆盖的字段）。
    assert R.panel_host_caption("A", R.CAPTION_PANEL, {}) == R.CAPTION_PANEL
    assert R.panel_host_caption("A", R.CAPTION_PANEL, {"iso": "800"}) == R.CAPTION_PANEL
    ca = R.panel_host_caption("A", R.CAPTION_PANEL, full)
    assert ca.startswith(R.CAPTION_PANEL) and "宿主改值格：AF Mode / File Format / HDR Capture" in ca
    assert ca.endswith("（仅 changed 项覆盖手册示例）")
    clv = R.panel_host_caption("LV", R.CAPTION_PANEL_LV, full)
    assert clv.startswith(R.CAPTION_PANEL_LV) and "宿主改值格：File Format / HDR Capture" in clv
    assert "AF Mode" not in clv
    assert R.panel_host_caption("LV", R.CAPTION_PANEL_LV, {"focus": "MF"}) == R.CAPTION_PANEL_LV
    cc = R.panel_host_caption("C", R.CAPTION_PANEL_C, full)
    assert cc.startswith(R.CAPTION_PANEL_C) and "宿主改值格：Exposure Setting / HDR Capture" in cc
    assert "File Format" not in cc and "AF Mode" not in cc
    assert R.panel_host_caption("C", R.CAPTION_PANEL_C, {"format": "RAW+"}) == R.CAPTION_PANEL_C


def test_render_panel_values_none_or_empty_and_same_as_sample_bytes():
    # 默认路径 / None / {} 三态逐字节相同（A/LV/C；既有默认 hash 守卫仍在 test_ui_hostparams）
    for fn in (R.render_panel, R.render_panel_lv, R.render_panel_c):
        base = fn().tobytes()
        assert fn(values=None).tobytes() == base
        assert fn(values={}).tobytes() == base
    # A：覆盖值与手册示例相同时（focus AF.S / format JPEG / filter OFF）→ 像素不变。
    a0 = R.render_panel().tobytes()
    assert R.render_panel(values={"focus": "AF.S"}).tobytes() == a0
    assert R.render_panel(values={"format": "JPEG"}).tobytes() == a0
    assert R.render_panel(values={"filter": "OFF"}).tobytes() == a0
    assert R.render_panel(values={"focus": "AF.S", "format": "JPEG", "filter": "OFF"}).tobytes() == a0
    # C：默认 P/Program AE、HDR OFF；覆盖同值不变；focus/format 不是 C 的映射 → 忽略。
    c0 = R.render_panel_c().tobytes()
    assert R.render_panel_c(values={"exposure_mode": "P"}).tobytes() == c0
    assert R.render_panel_c(values={"filter": "OFF"}).tobytes() == c0
    assert R.render_panel_c(values={"focus": "MF", "format": "RAW+"}).tobytes() == c0
    # LV：focus 不入 LV 映射（#16 为人脸图标）→ 不变；format/filter 同值不变。
    lv0 = R.render_panel_lv().tobytes()
    assert R.render_panel_lv(values={"focus": "MF"}).tobytes() == lv0
    assert R.render_panel_lv(values={"format": "JPEG", "filter": "OFF"}).tobytes() == lv0
    # 不同覆盖值 → 与默认不同，且各不相同。
    a_focus = R.render_panel(values={"focus": "AF.C"}).tobytes()
    a_fmt = R.render_panel(values={"format": "RAW+"}).tobytes()
    a_hdr = R.render_panel(values={"filter": "HDR 1"}).tobytes()
    assert len({a0, a_focus, a_fmt, a_hdr}) == 4
    lv_fmt = R.render_panel_lv(values={"format": "RAW+"}).tobytes()
    lv_hdr = R.render_panel_lv(values={"filter": "HDR 2"}).tobytes()
    assert len({lv0, lv_fmt, lv_hdr}) == 3
    c_modes = [R.render_panel_c(values={"exposure_mode": m}).tobytes() for m in ("P", "Tv", "TAv", "M", "B", "X")]
    assert len(set(c_modes)) == 6 and c_modes[0] == c0
    c_hdr = R.render_panel_c(values={"filter": "HDR 3"}).tobytes()
    assert c_hdr not in set(c_modes) and c_hdr != c0


def test_realstatus_panel_hostsync_capture_info_caption_roundtrip(tmp_path):
    path = tmp_path / "x.png"
    src = R.RealStatusSource(path)
    # 进入 panel（A）→ 默认：无覆盖、默认 caption、默认像素、footer info 完整。
    assert src.handle_key("KEY8F") is True and src.page == "panel" and src.panel_variant == "A"
    cap = src.capture()
    i = cap["info"]
    assert i["page"] == "panel" and i["panel_variant"] == "A"
    assert i["panel_host_overrides"] == {} and i["panel_host_fields"] == {}
    assert src.caption == R.CAPTION_PANEL and "宿主改值格" not in src.caption
    a0 = Image.open(path).tobytes() == R.render_panel().tobytes()
    assert a0
    # 改 focus（AF.C）：A 覆盖 #16；caption 加说明；像素 = render_panel(values)。
    assert src.adjust_host_param("focus", 1) is True and src.host_params.value("focus") == "AF.C"
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {"focus": "AF.C"}
    assert i["panel_host_fields"] == {"focus": 16}
    assert "宿主改值格：AF Mode" in src.caption and "仅 changed 项" in src.caption
    assert Image.open(path).tobytes() == R.render_panel(values={"focus": "AF.C"}).tobytes()
    # 再加 format=RAW+：A 覆盖 #16/#19；caption 两字段。
    assert src.set_host_param("format", "RAW+") is True
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {"focus": "AF.C", "format": "RAW+"}
    assert i["panel_host_fields"] == {"focus": 16, "format": 19}
    assert "AF Mode / File Format" in src.caption
    assert Image.open(path).tobytes() == R.render_panel(values={"focus": "AF.C", "format": "RAW+"}).tobytes()
    # 切 LV：focus 不再覆盖（只 format 19）；caption 不再提 AF Mode。
    assert src.handle_key("4WR") is True and src.panel_variant == "LV"
    cap = src.capture(); i = cap["info"]
    assert i["panel_variant"] == "LV" and i["panel_host_fields"] == {"format": 19}
    assert "宿主改值格：File Format" in src.caption and "AF Mode" not in src.caption
    assert Image.open(path).tobytes() == R.render_panel_lv(values={"focus": "AF.C", "format": "RAW+"}).tobytes()
    # 切 C：exposure_mode 未改（P），filter 未改；focus/format 不入 C 映射 → 无宿主改值格，默认 caption/pixels。
    assert src.handle_key("4WR") is True and src.panel_variant == "C"
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_fields"] == {} and src.caption == R.CAPTION_PANEL_C
    assert Image.open(path).tobytes() == R.render_panel_c().tobytes()
    # C 上改 exposure_mode=Tv / filter=HDR 2：覆盖 #23/#2 与 #9。
    assert src.set_host_param("exposure_mode", "Tv") is True
    assert src.set_host_param("filter", "HDR 2") is True
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {"exposure_mode": "Tv", "filter": "HDR 2", "focus": "AF.C", "format": "RAW+"}
    assert i["panel_host_fields"] == {"exposure_mode": 23, "filter": 9}
    assert "宿主改值格：Exposure Setting / HDR Capture" in src.caption
    assert Image.open(path).tobytes() == R.render_panel_c(values=i["panel_host_overrides"]).tobytes()
    # 全恢复：panel C 回默认；切回 A / LV 也回默认 caption + 默认像素。
    assert src.reset_host_params() is True
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {} and i["panel_host_fields"] == {}
    assert src.caption == R.CAPTION_PANEL_C and Image.open(path).tobytes() == R.render_panel_c().tobytes()
    assert src.handle_key("4WL") is True and src.panel_variant == "LV"
    src.capture(); assert src.caption == R.CAPTION_PANEL_LV and Image.open(path).tobytes() == R.render_panel_lv().tobytes()
    assert src.handle_key("4WL") is True and src.panel_variant == "A"
    src.capture(); assert src.caption == R.CAPTION_PANEL and Image.open(path).tobytes() == R.render_panel().tobytes()

def test_panel_host_jpeg_pixels_and_quality_field20():
    hp = HostParams()
    hp.set_value("jpeg_pixels", "14M"); hp.set_value("jpeg_quality", "GOOD")
    ov = hp.panel_overrides()
    assert ov == {"jpeg_pixels": "14M", "jpeg_quality": "GOOD"}
    assert R.panel_host_fields("A", ov) == {"jpeg_pixels": 20, "jpeg_quality": 20}
    assert R.panel_host_fields("LV", ov) == {"jpeg_pixels": 20, "jpeg_quality": 20}
    assert R.panel_host_fields("C", ov) == {}
    cap = R.panel_host_caption("A", R.CAPTION_PANEL, ov)
    assert "宿主改值格：JPEG Pixels / JPEG Quality" in cap
    assert "JPEG Pixels / JPEG Quality" in R.panel_host_caption("LV", R.CAPTION_PANEL_LV, ov)
    assert R.panel_host_caption("C", R.CAPTION_PANEL_C, ov) == R.CAPTION_PANEL_C
    # 默认/同示例值（ L / BEST ）→ 字节不变；changed 值不同 → 像素不同；C 不受 jpeg 字段影响。
    a0 = R.render_panel().tobytes(); lv0 = R.render_panel_lv().tobytes(); c0 = R.render_panel_c().tobytes()
    assert R.render_panel(values={"jpeg_pixels": "L", "jpeg_quality": "BEST"}).tobytes() == a0
    assert R.render_panel_lv(values={"jpeg_pixels": "L", "jpeg_quality": "BEST"}).tobytes() == lv0
    a_vals = [{"jpeg_pixels": "14M"}, {"jpeg_pixels": "6M"}, {"jpeg_pixels": "2M"},
              {"jpeg_quality": "GOOD"}, {"jpeg_quality": "BETTER"},
              {"jpeg_pixels": "14M", "jpeg_quality": "GOOD"}]
    seen = {a0}
    for v in a_vals:
        ab = R.render_panel(values=v).tobytes(); lvb = R.render_panel_lv(values=v).tobytes()
        assert ab != a0 and lvb != lv0 and ab != lvb
        assert ab not in seen, v
        seen.add(ab)
        assert R.render_panel_c(values=v).tobytes() == c0
    # 不同像素与不同品质/组合都产生不同像素（A）
    assert len({R.render_panel(values=v).tobytes() for v in a_vals}) == len(a_vals) == 6


def test_realstatus_panel_jpeg20_roundtrip(tmp_path):
    path = tmp_path / "x.png"
    src = R.RealStatusSource(path)
    assert src.handle_key("KEY8F") is True and src.page == "panel" and src.panel_variant == "A"
    assert src.adjust_host_param("jpeg_pixels", 1) is True and src.host_params.value("jpeg_pixels") == "14M"
    assert src.adjust_host_param("jpeg_quality", 1) is True and src.host_params.value("jpeg_quality") == "BETTER"
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {"jpeg_pixels": "14M", "jpeg_quality": "BETTER"}
    assert i["panel_host_fields"] == {"jpeg_pixels": 20, "jpeg_quality": 20}
    assert "宿主改值格：JPEG Pixels / JPEG Quality" in src.caption
    assert Image.open(path).tobytes() == R.render_panel(values={"jpeg_pixels": "14M", "jpeg_quality": "BETTER"}).tobytes()
    # LV 同 A 布局：#20 同样覆盖
    assert src.handle_key("4WR") is True and src.panel_variant == "LV"
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_fields"] == {"jpeg_pixels": 20, "jpeg_quality": 20}
    assert "JPEG Pixels / JPEG Quality" in src.caption
    assert Image.open(path).tobytes() == R.render_panel_lv(values={"jpeg_pixels": "14M", "jpeg_quality": "BETTER"}).tobytes()
    # C 无 #20 宿主映射（C 的 #20 是 FHD/视频字段）：jpeg changed 不覆盖，caption/pixels 默认；但 filter/exposure_mode 仍若 changed 才覆盖
    assert src.handle_key("4WR") is True and src.panel_variant == "C"
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {"jpeg_pixels": "14M", "jpeg_quality": "BETTER"}
    assert i["panel_host_fields"] == {} and src.caption == R.CAPTION_PANEL_C
    assert Image.open(path).tobytes() == R.render_panel_c().tobytes()
    # 回 A；把像素改 2M、品质 GOOD：新像素仍不同且 bytes == render
    assert src.handle_key("4WL") is True and src.handle_key("4WL") is True and src.panel_variant == "A"
    assert src.set_host_param("jpeg_pixels", "2M") is True and src.set_host_param("jpeg_quality", "GOOD") is True
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_fields"] == {"jpeg_pixels": 20, "jpeg_quality": 20}
    assert Image.open(path).tobytes() == R.render_panel(values={"jpeg_pixels": "2M", "jpeg_quality": "GOOD"}).tobytes()
    # 只改回一个（像素回默认 24M → 不再 changed，overrides 仅 jpeg_quality；面板 #20 显示 L + GOOD）
    assert src.set_host_param("jpeg_pixels", "24M") is True
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_overrides"] == {"jpeg_quality": "GOOD"}
    assert i["panel_host_fields"] == {"jpeg_quality": 20}
    assert "宿主改值格：JPEG Quality" in src.caption and "JPEG Pixels" not in src.caption
    assert Image.open(path).tobytes() == R.render_panel(values={"jpeg_quality": "GOOD"}).tobytes()
    assert src.reset_host_params() is True
    cap = src.capture(); i = cap["info"]
    assert i["panel_host_fields"] == {} and src.caption == R.CAPTION_PANEL
    assert Image.open(path).tobytes() == R.render_panel().tobytes()
