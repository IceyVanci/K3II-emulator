# -*- coding: utf-8 -*-
"""固件文本渲染（k3ii/host/fwtext.py）的回归。

一半用例是纯函数（不需要模拟器），一半需要检查点（固件渲染器要在真实上下文里跑）。
缺检查点时只跳过需要模拟器的那几条 —— 跳过不等于通过。
"""

import pathlib

import pytest

from k3ii.host.fwtext import (CH_MAX, CH_MIN, CELL_H, CELL_W, GREEN, WHITE,
                              FirmwareText, renderable)

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
CKPT = ROOT / "_checkpoints" / "boot.k3s"

needs_machine = pytest.mark.skipif(
    not (IMAGE.exists() and CKPT.exists()),
    reason="需要 _analysis/p0_image.bin 与 _checkpoints/boot.k3s（两者都不进 git）",
)


# ---- 纯函数 ---------------------------------------------------------
def test_renderable_accepts_ascii_range():
    assert renderable("PENTAX K-3 II") == []
    assert renderable("ISO 400") == []


def test_renderable_flags_unsupported_chars():
    assert renderable("abc\x01") == ["\x01"]
    assert renderable("中") == ["中"]          # 0x4E2D 超出固件字库范围
    assert CH_MIN == 0x20 and CH_MAX == 0x86


def test_stats_counts_words_not_bytes():
    buf = (b"\x00\x00\x00\x00" + b"\xff\xff\xff\xfe") * 3
    s = FirmwareText.stats(buf)
    assert s["pixels"] == 6
    assert s["nonzero"] == 3
    assert s["colors"] == {0xFEFFFFFF: 3}


def test_to_rgb_channel_order():
    buf = (0x00112233).to_bytes(4, "little") + (0x00AABBCC).to_bytes(4, "little")
    rows = FirmwareText.to_rgb(buf, stride=2, lines=1)
    assert len(rows) == CELL_H
    assert bytes(rows[0]) == b"\x11\x22\x33\xaa\xbb\xcc"
    rows_bgra = FirmwareText.to_rgb(buf, stride=2, lines=1, bgra=True)
    assert bytes(rows_bgra[0]) == b"\x33\x22\x11\xcc\xbb\xaa"


def test_cell_geometry_is_firmware_measured():
    # 实测：字符步进 24 像素、字形行高 48 像素（_analysis/m14_b2_strdraw_probe.py）
    assert CELL_W == 24 and CELL_H == 48


# ---- 需要模拟器 -----------------------------------------------------
@pytest.fixture(scope="module")
def machine():
    from k3ii.engine import snapshot as S

    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(CKPT), mode="strict", with_devices=True)
    cpu.timer_enable = True
    return cpu


@pytest.fixture(scope="module")
def fw(machine):
    return FirmwareText(machine, stride=320)


@needs_machine
def test_draw_returns_full_buffer(fw):
    buf = fw.draw("A", 0, 0, lines=1)
    assert len(buf) == 320 * CELL_H * 4


@needs_machine
def test_draw_paints_only_palette_colors(fw):
    buf = fw.draw("A", 0, 0, lines=1, color=WHITE, bg=0)
    colors = FirmwareText.stats(buf)["colors"]
    assert set(colors) == {0xFE000000, 0xFEFFFFFF}, colors


@needs_machine
def test_color_argument_changes_pixels(fw):
    buf = fw.draw("A", 0, 0, lines=1, color=GREEN, bg=0)
    assert 0xFE00CC00 in FirmwareText.stats(buf)["colors"]


@needs_machine
def test_empty_string_paints_nothing(fw):
    buf = fw.draw("", 0, 0, lines=1, clear=True)
    assert FirmwareText.stats(buf)["nonzero"] == 0


def _rows_with_pixels(buf, stride=320):
    return {i // (stride * 4) for i in range(0, len(buf), 4)
            if buf[i:i + 4] != b"\x00\x00\x00\x00"}


@needs_machine
def test_line_index_maps_to_glyph_rows(fw):
    "实测（_analysis/m14_b2_coords.py）：line=y 落在第 48*y 行起，整格 48 行。"
    rows0 = _rows_with_pixels(fw.draw("A", 0, 0, lines=2, clear=True))
    assert rows0 and max(rows0) < CELL_H, "第 0 行不该越过 48 行"
    rows1 = _rows_with_pixels(fw.draw("A", 0, 1, lines=2, clear=True))
    assert rows1 and min(rows1) >= CELL_H, "第 1 行应从第 48 行开始"
    assert max(rows1) < 2 * CELL_H


@needs_machine
def test_column_index_advances_by_cell_width(fw):
    "实测：col=x 的起点是 24*x 像素（字形格 24 宽）。"
    def first_col(line=0, col=0):
        buf = fw.draw("A", col, line, lines=2, clear=True)
        cols = sorted({(i // 4) % 320 for i in range(0, len(buf), 4)
                       if buf[i:i + 4] != b"\x00\x00\x00\x00"})
        return cols[0] if cols else None

    a = first_col(col=0)
    b = first_col(col=2)
    assert a is not None and b is not None
    assert b - a == 2 * CELL_W


@needs_machine
def test_more_chars_more_pixels(fw):
    one = FirmwareText.stats(fw.draw("A", 0, 0, lines=1))["nonzero"]
    more = FirmwareText.stats(fw.draw("AAAAA", 0, 0, lines=1))["nonzero"]
    assert more > one * 3

@needs_machine
def test_drawn_buffer_survives_firmware_upload(machine):
    "固件画的缓冲交给固件的层上传函数后，DPU 捕获应逐字相同（_analysis/m14_r02b_chain.py）。"
    from k3ii.host.fwtext import FirmwareText as FT
    from k3ii.host.fwupload import FirmwareUpload

    drawer = FT(machine, base=0x59000000, stride=96, size=0x20000)
    buf = drawer.draw("A", 0, 0, lines=1, color=WHITE, bg=0)
    up = FirmwareUpload(machine)
    res = up.push(0x59000000, n_bytes=len(buf))
    assert res["ret"] is not None, "固件上传函数没有回到返桩"
    assert len(res["words"]) == len(res["entries"]) > 0
    want = [int.from_bytes(buf[i:i + 4], "little") for i in range(0, len(buf), 4)]
    got = res["words"][:len(want)]
    same = sum(1 for a, b in zip(want, got) if a == b)
    assert same == len(want), "逐字相同 %d / %d" % (same, len(want))
