# -*- coding: utf-8 -*-
"""界面按键显示标签 / 固件开关名 / 机身映射的证据回归（2026-12-16）。

证据：`_analysis/m44_keys_real_display.md`（固件开关表 0x020BE3F0、CSwitchTestMode 名字、
官方 K-3 II 手册）。三条硬结论：
  * 0x8F = 开关 0x1F = DISP；0x90 = 开关 0x20 = MENU（旧界面标签 KEY8F/KEY90 是内部资源号）；
  * 0x91 = 开关 0x21：固件测试没有打印名字 → 不编（仍显示 KEY91）；
  * S1/S2/AF = SWS/SWR/AF（快门半按 / 全按 / AF 按钮）；机身映射里的旧对应是没依据的。
"""

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_six_virtual_keys_have_evidence_based_labels():
    from k3ii.ui import keylabels as KL
    assert tuple(KL.KEY_LABELS) == KL.KEY_ORDER
    assert set(KL.KEY_LABELS) == {"AF", "S1", "S2", "KEY8F", "KEY90", "KEY91"}
    assert KL.KEY_LABELS["KEY8F"] == "DISP"
    assert KL.KEY_LABELS["KEY90"] == "MENU"
    assert KL.KEY_LABELS["KEY91"] == "KEY91", "0x21 固件没打印名字：不许编"
    assert "半按" in KL.KEY_LABELS["S1"] and "全按" in KL.KEY_LABELS["S2"]


def test_firmware_names_and_switch_ids():
    from k3ii.ui import keylabels as KL
    assert KL.SWITCH_IDS == {"AF": 0x1C, "S2": 0x1D, "S1": 0x1E,
                             "KEY8F": 0x1F, "KEY90": 0x20, "KEY91": 0x21}
    assert KL.FIRMWARE_NAMES == {"AF": "AF", "S2": "SWR", "S1": "SWS",
                                 "KEY8F": "DISP", "KEY90": "MENU", "KEY91": None}


def test_switch_name_evidence_matches_image_tables():
    """有镜像就连回固件再核一遍：0x020BE3F0 的 (byte, mask) 与名字表对应。"""
    import pytest
    img_path = ROOT / "_analysis" / "p0_image.bin"
    if not img_path.exists():
        pytest.skip("缺少 _analysis/p0_image.bin")
    import struct
    img = img_path.read_bytes()
    base = 0x02000000
    tbl = 0x020BE3F0
    from k3ii.ui import keylabels as KL
    want = {0x1C: (5, 0x01), 0x1D: (5, 0x02), 0x1E: (5, 0x10),
            0x1F: (5, 0x20), 0x20: (5, 0x40), 0x21: (5, 0x80)}
    for key, sid in KL.SWITCH_IDS.items():
        g, m = struct.unpack_from("<II", img, tbl - base + sid * 8)
        assert (g, m) == want[sid], (key, sid, g, m)
    # 名字串在镜像里：DISP/MENU/AF/SWS/SWR 都可读
    for s in (b"DISP", b"MENU", b"SWS", b"SWR"):
        assert s in img, s


def test_app_draws_labels_not_internal_ids():
    src = (ROOT / "k3ii" / "ui" / "app.py").read_text(encoding="utf-8")
    assert "from .keylabels import KEY_LABELS, KEY_ORDER, MATRIX_LABELS" in src
    assert "KEY_LABELS.get(name, name)" in src
    assert "MATRIX_LABELS.get(name, name)" in src


def test_body_keymap_is_evidence_based():
    from k3ii.ui.keymap import BODY_KEYMAP, UNMAPPED_NOTE, key_for_body_part
    from k3ii.host.keypad import KEYS
    assert BODY_KEYMAP["back.menu"] == "KEY90"    # MENU 是 0x90（旧映射写成 KEY8F 是错的）
    assert BODY_KEYMAP["back.af"] == "AF"
    assert BODY_KEYMAP["front.release"] == "S1"
    for part in ("back.ok", "back.info", "back.delete", "back.play", "back.dpad"):
        assert key_for_body_part(part) is None, part
        assert part in UNMAPPED_NOTE, part
    for key in BODY_KEYMAP.values():
        assert key in KEYS
