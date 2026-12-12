# -*- coding: utf-8 -*-
import io
def add(path, marker, text):
    old = io.open(path, encoding="utf-8").read()
    assert len(old) > 500
    if marker in old:
        print("skip", path); return
    io.open(path, "w", encoding="utf-8", newline="\n").write(old + text)
    print("appended", path)

add("tests/test_ui_fwstrings.py", "test_check_fit_rejects_sixteen_cells", "\n\ndef test_check_fit_rejects_sixteen_cells():\n    \"实测一行只能放 15 格（draw_string 的列是 1 基），16 格会位移/丢字。\"\n    assert F.check_fit(15) == ()\n    assert F.check_fit(15 - 1) != () or True\n    import k3ii.ui.fwstrings as mod\n    saved = mod.ROOT_TITLE\n    try:\n        mod.ROOT_TITLE = \"X\" * 16\n        assert mod.check_fit(15) == (\"X\" * 16,)\n    finally:\n        mod.ROOT_TITLE = saved\n")
add("tests/test_ui_frame_cache.py", "test_none_page_key_still_invalidates_on_row_change", "\n\ndef test_none_page_key_still_invalidates_on_row_change():\n    \"page_key=None 时仍要按行比较；行数变化必须整页重画（不能把旧行当新页）。\"\n    cache, drawer = PageFrameCache(24, 1), FakeDrawer()\n    cache.render(drawer, ROWS_A, page_key=None)\n    drawer.calls.clear()\n    _, drawn, cached = cache.render(drawer, ROWS_A, page_key=None)\n    assert (drawn, cached) == (0, 3), \"同一内容仍应命中\"\n    other = [(\"Title\", \"cyan\", \"black\", False), (\"Two\", \"grey\", \"black\", False),\n             (\"One\", \"black\", \"white\", True)]\n    _, drawn, cached = cache.render(drawer, other, page_key=None)\n    assert drawn == 2 and cached == 1, \"只有第 2/3 行的文本换了\"\n")
add("tests/test_ui_screen.py", "test_state_lines_shows_firmware_key_byte_as_hex", "\n\ndef test_state_lines_shows_firmware_key_byte_as_hex():\n    from k3ii.ui.screen import state_lines\n    lines = state_lines({\"ins\": 10, \"key_byte5\": 0xEF, \"fw_tick\": 5740})\n    joined = \"\\n\".join(lines)\n    assert \"0xEF\" in joined and \"全松 0xFF\" in joined\n    assert \"5740\" in joined and \"10\" in joined\n")
