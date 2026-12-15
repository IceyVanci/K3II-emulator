# -*- coding: utf-8 -*-
"""跨会话字形图集（k3ii/ui/glyph_atlas.py）的回归。

覆盖的判据（每条都能指回 _analysis/atlas/atlas_bench.py 的实测口径）：
  * 落盘 -> 读回**逐字节**不丢：图集条目与"同一 (字符,前景,背景) 现画一次"相同；
  * 用图集拼出来的一页与"整页直调固件"拼出来的一页**逐字节相同**（差异字节 0）；
  * 灌进 GlyphCache 之后**一次固件都不调**（命中 = 纯拷贝）；图集没覆盖的键仍然回落固件；
  * 指纹不符 / 缺字段 / 魔数坏 / 版本不符 / 截断 / 载荷被改 —— 一律拒绝复用（fail-closed）；
  * 序列化确定性：同样内容 -> 同样字节（便于比对与复现）。

绝大多数用例用假渲染器（不需要模拟器）；最后一条真实固件用例在缺检查点时只跳过。
"""

import hashlib
import pathlib

import pytest

from k3ii.ui.glyph_atlas import (CH_MAX, CH_MIN, PRINTABLE, UI_COLOURS, GlyphAtlas,
                                 FONT_TABLE, GLYPH_BLIT, GLYPH_STREAM, PROBE_REGIONS,
                                 PROBE_BYTES, RENDERER_ENTRY, atlas_keys, default_path,
                                 diff_fingerprint,
                                 image_digest, make_fingerprint,
                                 renderer_digest, renderer_digest_from_memory)
from k3ii.ui.glyph_cache import BPP, CELL_H, CELL_W, PALETTE_NAMES, GlyphCache, col_x

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
CKPT = ROOT / "_checkpoints" / "boot.k3s"
STRIDE = 384
CELL_BYTES = CELL_W * CELL_H * BPP

needs_machine = pytest.mark.skipif(
    not (IMAGE.exists() and CKPT.exists()),
    reason="需要 _analysis/p0_image.bin 与 _checkpoints/boot.k3s（两者都不进 git）",
)


class FakeRender:
    """假固件渲染器：位图内容由 (字符, 前景, 背景) 唯一决定；可以要求「不许被调」。"""

    def __init__(self, forbid=False):
        self.calls = []
        self.forbid = forbid

    def __call__(self, ch, fg, bg):
        if self.forbid:
            raise AssertionError("这一格应该由图集提供，不该调渲染器：%r" % ((ch, fg, bg),))
        self.calls.append((ch, fg, bg))
        # 每格都有可分辨的填充（含背景色），便于发现"串味"和"贴错位"。
        bg_word = (0xFE000000 | (int(bg) << 8)).to_bytes(4, "little")
        ink_word = (0xFE000000 | (ord(ch) << 16) | ((int(fg) & 0xFF) << 8)
                    | (int(bg) & 0xFF)).to_bytes(4, "little")
        out = bytearray()
        for y in range(CELL_H):
            for x in range(CELL_W):
                out += ink_word if (x + y) % 5 == 0 else bg_word
        return bytes(out)


ROWS = [
    ("PENTAX K-3 II", 6, 0),      # 标题：青字黑底
    ("Date Format", 10, 0),       # 灰字黑底
    ("Composite Mode", 0, 7),     # 选中反显：黑字白底
]


def make_cache(**kw):
    render = FakeRender()
    kw.setdefault("stride", STRIDE)
    kw.setdefault("palette", PALETTE_NAMES)
    return GlyphCache(render_cb=render, **kw), render


def build_atlas(chars="AB ", colours=((7, 0), (0, 7)), **kw):
    cache, render = make_cache()
    fp = make_fingerprint(image_sha16="0123456789abcdef", renderer_digest="fedcba9876543210")
    atlas = GlyphAtlas.build_from_cache(cache, atlas_keys(chars, colours),
                                        fingerprint=fp, meta=kw.get("meta"))
    return atlas, cache, render, fp


def build_page_from_cache(cache, rows, stride=STRIDE):
    page = bytearray(stride * CELL_H * len(rows) * BPP)
    for i, (text, fg, bg) in enumerate(rows):
        cache.blit_text(page, 0, i, text, fg, bg, stride=stride)
    return page


def build_page_direct(render, rows, stride=STRIDE):
    "0% 命中：逐格直接渲染再手工拼接（对照基准）。"
    page = bytearray(stride * CELL_H * len(rows) * BPP)
    for i, (text, fg, bg) in enumerate(rows):
        for c, ch in enumerate(text):
            cell = render(ch, fg, bg)
            x, y0 = col_x(c), CELL_H * i
            for yy in range(CELL_H):
                o = ((y0 + yy) * stride + x) * BPP
                page[o:o + CELL_W * BPP] = cell[yy * CELL_W * BPP:(yy + 1) * CELL_W * BPP]
    return page


# ---- 1) 落盘/读回：逐字节不丢 -----------------------------------------
def test_save_and_load_round_trip_preserves_every_cell(tmp_path):
    atlas, _, _, fp = build_atlas()
    path = tmp_path / "glyphs.bin"
    info = atlas.save(path)
    assert path.exists() and info["entries"] == len(atlas)
    assert info["bytes"] == path.stat().st_size
    assert info["file_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    res = GlyphAtlas.load(path, expect=fp)
    assert res.ok and res.reason == "ok"
    assert res.atlas.cells == atlas.cells, "读回的每一格都必须与写盘前逐字节相同"
    assert res.atlas.fingerprint == atlas.fingerprint


def test_saved_file_is_deterministic():
    a1, _, _, _ = build_atlas(meta={"built_at": "2026-12-14T00:00:00+0800"})
    a2, _, _, _ = build_atlas(meta={"built_at": "2026-12-14T00:00:00+0800"})
    assert a1.to_bytes() == a2.to_bytes(), "同样内容必须序列化成同样的字节"
    a3, _, _, _ = build_atlas(meta={"built_at": "2026-12-14T00:00:01+0800"})
    assert a3.to_bytes() != a1.to_bytes(), "meta 不同就该不同（但 cells 部分仍一致）"
    assert a3.cells == a1.cells


# ---- 2) 灌进缓存后：命中 = 纯拷贝，一次固件都不调 ---------------------
def test_prime_makes_every_cell_a_hit_without_calling_the_renderer():
    atlas, _, _, _ = build_atlas()
    cache = GlyphCache(render_cb=FakeRender(forbid=True), stride=STRIDE,
                       palette=PALETTE_NAMES)
    added = atlas.prime(cache)
    assert added == len(atlas)
    for (ch, fg, bg), cell in atlas.cells.items():
        assert cache.render_char(ch, fg, bg) == cell, "命中必须贴出图集里的那一格"
    st = cache.stats()
    assert (st["misses"], st["draws"]) == (0, 0), "灌过图集后不该再调渲染器"
    assert st["hits"] == len(atlas)


def test_prime_keeps_already_drawn_cells_and_is_idempotent():
    atlas, _, _, _ = build_atlas()
    warm = FakeRender()
    cache = GlyphCache(render_cb=warm, stride=STRIDE, palette=PALETTE_NAMES)
    own = cache.render_char("A", 7, 0)      # 先自己画一格（内存版已有的内容）
    added = atlas.prime(cache)
    assert added == len(atlas) - 1, "已经画过的那条不能被覆盖"
    assert cache.render_char("A", 7, 0) == own
    assert atlas.prime(cache) == 0, "再灌一次应该一条都灌不进去"
    assert len(warm.calls) == 1


def test_primed_cache_paints_the_same_page_as_direct_firmware():
    atlas, _, _, _ = build_atlas(chars="PENTAX K-3 II", colours=((6, 0),))
    primed = GlyphCache(render_cb=FakeRender(forbid=True), stride=STRIDE,
                        palette=PALETTE_NAMES)
    atlas.prime(primed)
    via_atlas = build_page_from_cache(primed, [(text, 6, 0) for text, _, _ in ROWS[:1]])
    direct = build_page_direct(FakeRender(), [(text, 6, 0) for text, _, _ in ROWS[:1]])
    diff = sum(1 for i in range(0, len(direct), BPP)
               if via_atlas[i:i + BPP] != direct[i:i + BPP])
    assert diff == 0 and via_atlas == direct, "图集拼页与直接渲染必须逐字节相同"


def test_uncovered_key_falls_back_to_the_renderer():
    atlas, _, _, _ = build_atlas(chars="AB")
    render = FakeRender()
    cache = GlyphCache(render_cb=render, stride=STRIDE, palette=PALETTE_NAMES)
    atlas.prime(cache)
    cache.render_char("Z", 7, 0)                 # 图集没这个键
    assert render.calls == [("Z", 7, 0)], "没覆盖的组合必须回落固件画（正确性优先）"
    assert cache.stats()["misses"] == 1


def test_colour_names_resolve_to_the_same_atlas_entry():
    atlas, _, _, _ = build_atlas(chars="A", colours=((7, 0),))
    cache = GlyphCache(render_cb=FakeRender(forbid=True), stride=STRIDE,
                       palette=PALETTE_NAMES)
    atlas.prime(cache)
    assert cache.render_char("A", "white", "black") == atlas.cells[("A", 7, 0)]
    assert cache.stats()["draws"] == 0


# ---- 3) 指纹：不匹配就不复用（fail-closed）----------------------------
def test_fingerprint_mismatch_refuses_to_reuse_the_atlas(tmp_path):
    atlas, _, _, _ = build_atlas()
    path = tmp_path / "glyphs.bin"
    atlas.save(path)
    bad = make_fingerprint(image_sha16="ffffffffffffffff", renderer_digest="fedcba9876543210")
    res = GlyphAtlas.load(path, expect=bad)
    assert res.ok is False and res.reason == "fingerprint"
    assert res.atlas is None, "指纹不符时不许把图集交给调用方"
    assert ("image_sha16", "ffffffffffffffff", "0123456789abcdef") in res.detail


def test_missing_fingerprint_field_counts_as_mismatch():
    atlas, _, _, _ = build_atlas()
    res = GlyphAtlas.from_bytes(atlas.to_bytes(),
                                expect={"renderer_digest": "0000000000000000"})
    assert res.ok is False and res.reason == "fingerprint"
    assert res.detail == [("renderer_digest", "0000000000000000", "fedcba9876543210")]
    res2 = GlyphAtlas.from_bytes(atlas.to_bytes(), expect={"no_such_field": 1})
    assert res2.ok is False and res2.detail[0][2] is None, "缺字段也算不匹配"


def test_diff_fingerprint_normalises_address_and_int_fields():
    expect = {"renderer_entry": "0x0282AC54", "glyph_blit": 0x0282A940, "cell_w": 24}
    actual = {"renderer_entry": "0282ac54", "glyph_blit": "0x0282A940", "cell_w": "24"}
    assert diff_fingerprint(expect, actual) == []
    bad = dict(actual, cell_w=25)
    assert diff_fingerprint(expect, bad) == [("cell_w", 24, 25)]


# ---- 4) 坏文件：一律拒绝，且不抛异常 ---------------------------------
def _bytes_ok(atlas):
    return atlas.to_bytes()


def test_bad_magic_is_rejected():
    atlas, _, _, _ = build_atlas()
    raw = _bytes_ok(atlas)
    res = GlyphAtlas.from_bytes(b"XXXXXXXX" + raw[8:])
    assert res.ok is False and res.reason == "magic" and res.atlas is None


def test_wrong_version_is_rejected():
    atlas, _, _, _ = build_atlas()
    raw = _bytes_ok(atlas)
    res = GlyphAtlas.from_bytes(raw[:8] + (99).to_bytes(4, "little") + raw[12:])
    assert res.ok is False and res.reason == "version"


def test_truncated_file_is_rejected():
    atlas, _, _, _ = build_atlas()
    raw = _bytes_ok(atlas)
    for cut in (0, 5, 12, 20, len(raw) // 2, len(raw) - 3):
        res = GlyphAtlas.from_bytes(raw[:cut])
        assert res.ok is False and res.atlas is None, "截断在 %d 字节处也必须拒绝" % cut
        assert res.reason in ("truncated", "header", "payload", "entries", "cell-size")


def test_tampered_payload_is_rejected():
    atlas, _, _, _ = build_atlas()
    raw = bytearray(_bytes_ok(atlas))
    raw[-10] ^= 0xFF           # 改压缩载荷里的一个字节
    res = GlyphAtlas.from_bytes(bytes(raw))
    assert res.ok is False and res.atlas is None
    assert res.reason in ("payload", "payload-sha")


def test_missing_file_reports_missing_instead_of_raising(tmp_path):
    res = GlyphAtlas.load(tmp_path / "nope.bin")
    assert res.ok is False and res.reason == "missing" and res.atlas is None


# ---- 5) 参数校验 / 覆盖率 ---------------------------------------------
def test_add_rejects_bad_character_and_bad_cell_length():
    atlas = GlyphAtlas()
    with pytest.raises(ValueError):
        atlas.add("AB", 7, 0, bytes(CELL_BYTES))
    with pytest.raises(ValueError):
        atlas.add("A", 7, 0, bytes(CELL_BYTES - 4))
    with pytest.raises(ValueError):
        atlas.add("A", 999, 0, bytes(CELL_BYTES))
    atlas.add("A", 7, 0, bytes(CELL_BYTES))
    assert len(atlas) == 1 and atlas.cell_bytes == CELL_BYTES


def test_prime_refuses_a_cache_with_different_cell_geometry():
    atlas, _, _, _ = build_atlas()
    small = GlyphCache(render_cb=FakeRender(), stride=STRIDE, cell_w=12, cell_h=24)
    with pytest.raises(ValueError):
        atlas.prime(small)
    with pytest.raises(TypeError):
        atlas.prime(object())


def test_coverage_reports_missing_keys_and_resolves_colour_names():
    atlas, _, _, _ = build_atlas(chars="AB ", colours=((7, 0), (0, 7)))
    cov = atlas.coverage([("A B", "white", "black"), ("CAB", "black", "white")])
    assert cov["cells"] == 6 and cov["keys"] == 6, "3+3 个字符，6 个不同的键"
    assert cov["missing"] == [("C", 0, 7)]
    assert cov["missing_cells"] == 1 and cov["covered"] is False
    assert atlas.coverage([("AB", 7, 0)])["covered"] is True


def test_atlas_keys_covers_firmware_printable_range_and_ui_colours():
    keys = list(atlas_keys())
    assert len(PRINTABLE) == CH_MAX - CH_MIN + 1 == 103
    assert PRINTABLE[0] == " " and PRINTABLE[-1] == "\x86"
    assert len(keys) == 103 * len(UI_COLOURS)
    assert set(k[0] for k in keys) == set(PRINTABLE)
    assert {(fg, bg) for _, fg, bg in keys} == set(UI_COLOURS)
    # 7 组配色覆盖 fwmenu.MenuModel.page / screen.fw_text_page 实际用到的组合
    for pair in ((6, 0), (7, 0), (10, 0), (0, 7), (1, 0), (2, 0)):
        assert pair in set(UI_COLOURS)


def test_default_path_points_at_the_analysis_atlas_dir():
    p = default_path()
    assert p.name == "glyphs.bin"
    assert p.parent.name == "atlas" and p.parent.parent.name == "_analysis"


def test_image_and_renderer_digests_are_stable_and_sensitive():
    assert image_digest(b"abc") == hashlib.sha256(b"abc").hexdigest()[:16]
    # 假内存：四段探测区各 256 字节 + 调色板 64 字节（内容不重要，只要求可分辩）
    mem = {addr: bytes([0x10 + i]) * n for i, (addr, n) in enumerate(PROBE_REGIONS)}
    mem[0x029E399C] = b"\x33" * 64

    def read(addr, n):
        return mem[addr][:n]

    d1 = renderer_digest_from_memory(read)
    assert d1 == renderer_digest_from_memory(read), "同样内存必须给出同样摘要"
    mem2 = dict(mem)
    mem2[0x029E399C] = b"\x34" * 64
    assert renderer_digest_from_memory(lambda a, n: mem2[a][:n]) != d1, \
        "调色板被改，摘要必须变（否则图集会在错误的配色上被复用）"
    mem3 = dict(mem)
    mem3[GLYPH_STREAM] = b"\x55" * PROBE_BYTES
    assert renderer_digest_from_memory(lambda a, n: mem3[a][:n]) != d1, \
        "字库命令流被改，摘要必须变（同渲染器换字库的情形）"
    assert mem[FONT_TABLE] and mem[RENDERER_ENTRY] and mem[GLYPH_BLIT]


# ---- 6) 真实固件（缺检查点只跳过）------------------------------------
@pytest.fixture(scope="module")
def machine():
    from k3ii.engine import snapshot as S

    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(CKPT), mode="strict", with_devices=True)
    cpu.timer_enable = True
    return cpu


@needs_machine
def test_firmware_atlas_cells_equal_row_crops_and_page_is_identical(machine, tmp_path):
    """真实固件：整行画一次 -> 逐格裁下来建图集 -> 落盘 -> 读回灌进缓存 -> 拼整页，
    与"整页逐行直调固件"逐字节比较。这条把 _analysis/atlas/atlas_bench.py 的验收钉进回归。
    """
    from k3ii.host.fwtext import FirmwareText
    from k3ii.ui.glyph_atlas import CELL_H as _CELL_H

    drawer = FirmwareText(machine, stride=STRIDE, size=0x80000)
    text, fg, bg = "PENTAX K-3 II", 6, 0          # 14 格（固件一行最多 15 格）
    row = drawer.draw(text, 0, 0, lines=1, color=fg, bg=bg, clear=True)
    atlas = GlyphAtlas(fingerprint=make_fingerprint())
    from k3ii.ui.glyph_cache import crop_cell

    for i, ch in enumerate(text):
        atlas.add(ch, fg, bg, crop_cell(row, STRIDE, col_x(i)))
    path = tmp_path / "fw_glyphs.bin"
    atlas.save(path)
    res = GlyphAtlas.load(path, expect=make_fingerprint())
    assert res.ok, res.reason

    cache = GlyphCache(render_cb=FakeRender(forbid=True), stride=STRIDE,
                       palette=PALETTE_NAMES)
    assert res.atlas.prime(cache) == len(atlas)
    via_atlas = bytearray(STRIDE * _CELL_H * BPP)
    cache.blit_text(via_atlas, 0, 0, text, fg, bg, stride=STRIDE)
    assert bytes(via_atlas) == row, "图集拼出来的一行必须与固件画的同一行逐字节相同"

# ---- 7) G3：图集入库（2026-12-15）----------------------------------------
def test_committed_atlas_is_in_repo_and_loads():
    "G3：图集已入库（_analysis/atlas/glyphs.bin，41,824 B / 721 条），干净克隆也走 7.3 ms 路径；读回须通过校验。"
    p = default_path()
    assert p.exists(), "图集应已入库：%s" % p
    assert p.stat().st_size == 41824, "入库图集大小应为 41,824 B，实际 %d" % p.stat().st_size
    res = GlyphAtlas.load(p)
    assert res.ok, "入库图集应可读回并通过校验：%r" % (res.reason,)
    assert len(res.atlas) == 721


@needs_machine
def test_committed_atlas_fingerprint_matches_real_image(machine):
    "G3：入库图集的指纹必须与真实镜像 + 渲染器一致（否则干净克隆会 fail-closed 回退）。"
    expect = make_fingerprint(image_sha16=image_digest(IMAGE.read_bytes()),
                              renderer_digest=renderer_digest(machine))
    res = GlyphAtlas.load(default_path(), expect=expect)
    assert res.ok, "入库图集指纹与真实镜像/渲染器不符：%r %r" % (res.reason, res.detail)
    assert len(res.atlas) == 721


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))

