# -*- coding: utf-8 -*-
"""机身按键映射层（k3ii/ui/keymap.py）的单测。"""

import pytest

from k3ii.ui import keymap
from k3ii.ui.keymap import BODY_KEYMAP, UNMAPPED_NOTE, describe, key_for_body_part, mapped_parts


def test_every_mapped_key_exists_in_firmware_keypad():
    "映射到的键必须是 keypad.py 里真有的键，否则点下去只会报错。"
    from k3ii.host.keypad import KEYS

    for part_id, key in BODY_KEYMAP.items():
        assert key in KEYS, "%s 映射到不存在的键 %r" % (part_id, key)


def test_unmapped_returns_none_instead_of_guessing():
    assert key_for_body_part("back.dpad") is None
    assert key_for_body_part("back.lcd") is None
    assert key_for_body_part("") is None
    assert key_for_body_part(None) is None


def test_describe_separates_three_cases():
    assert "固件按键" in describe("back.menu")   # 2026-12-16：back.ok 改为未映射（4WOK 是矩阵位）
    assert "未映射" in describe("back.dpad")
    assert "纯装饰" in describe("back.lcd")


def test_every_part_id_shape_is_face_dot_name():
    for part_id in list(BODY_KEYMAP) + list(UNMAPPED_NOTE):
        assert part_id.count(".") == 1
        face, name = part_id.split(".")
        assert face in ("front", "back", "top") and name


def test_mapped_parts_is_sorted_and_complete():
    assert mapped_parts() == tuple(sorted(BODY_KEYMAP))
    assert len(mapped_parts()) == len(BODY_KEYMAP)


def test_keymap_module_does_not_import_tkinter():
    import ast, pathlib

    src = pathlib.Path(keymap.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in getattr(node, "names", [])]
            mod = getattr(node, "module", None) or ""
            assert "tkinter" not in (mod + " " + " ".join(names)), "映射层不该依赖 Tk"
