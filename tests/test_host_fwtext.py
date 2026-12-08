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

@needs_machine
def test_render_cost_stays_small_after_machine_advanced(machine):
    """钉住 TB 缓存修复（推进记录 §37）。

    修复前：机器 run() 过之后，脱离上下文的固件调用会因为返桩代码块已在翻译块缓存里、
    钩子不生效而**跑满预算**（3,000,000 条，慢 8 倍）。修复办法是直调前 uc.ctl_flush_tb()。
    这里把「一次渲染的指令数」钉在 10 万条以内：一旦有人删掉那行刷新、或换个不生效的钩子，
    这个测试会立刻红。
    """
    from k3ii.host.fwtext import FirmwareText

    ft = FirmwareText(machine, stride=384, size=0x80000)
    ft.draw("A", 0, 0, lines=1)              # 先画一次，让返桩块进 TB 缓存
    machine._stop_reason = ""
    machine.resume(machine.ins + 25_000)     # 再让机器跑一段（修复前正是这一步之后变慢）
    ins0 = machine.ins
    ft.draw("A", 0, 0, lines=1)
    used = machine.ins - ins0
    assert used < 100_000, "一次渲染用了 %d 条指令（修复后应约 8.7 万条）；TB 缓存问题可能复发" % used
    assert used > 1_000, "渲染几乎没跑，样本不可信：%d" % used

@needs_machine
def test_menu_page_uses_only_firmware_palette_colors(machine):
    "菜单页的每个像素都必须来自固件调色板（0x029E399C），不许出现宿主自造的颜色。"
    from k3ii.host.fwtext import FirmwareText as FT
    from k3ii.ui.fwmenu import MenuModel, render_page

    drawer = FT(machine, stride=384, size=0x80000)
    buf, rows = render_page(drawer, MenuModel(items=("CANCEL", "ENTER")))
    colours = set(FT.stats(buf)["colors"])
    allowed = {
        0xFE000000,   # 黑（背景）
        0xFEFFFFFF,   # 白（选中反显底）
        0xFECCCCCC,   # 浅灰（未选中文字）
        0xFE00FFFF,   # 青（标题）
        0xFEFF794C,   # 橙（底部提示）
        0xFE00CC00,   # 绿（保留）
        0xFEFFFF33,   # 黄（保留）
        0xFE3F3F3F,   # 深灰（保留）
    }
    assert colours, "菜单页没有画出任何像素"
    assert colours <= allowed, "出现了固件调色板之外的颜色：%s" % (colours - allowed)

@needs_machine
def test_one_text_line_survives_firmware_upload():
    """**一整行**固件字库文本（384×48 像素、N=2,304）走固件层上传后，窗口 A 必须逐字一致。

    为什么只做到「一行」：DPU 模型的地址空间是 `0x20800000-0x2082FFFF`（0x30000 字节），
    而固件上传按 `N*32` 字节写平面——一行是 N*32 = 73,728 字节（放得下），
    两行就是 147,456 字节（**超出模型地址空间**，严格模式下会报未映射写）。
    所以这条测试的规模上限是模型给的，不是固件给的。

    为什么自己恢复一台机器：上传要跑 ~52 万条指令，共享 fixture 里那台机器可能已经被
    别的用例推进/停在不同模式，直调偶发失败；这里用干净的检查点机器，1.3 s 换确定性。
    """
    from k3ii.engine import snapshot as S
    from k3ii.host.fwtext import FirmwareText as FT
    from k3ii.host.fwupload import FirmwareUpload
    from k3ii.ui.fwmenu import MenuModel, render_page

    cpu, _ = S.restore(IMAGE.read_bytes(), S.read(CKPT), mode="strict", with_devices=True)
    cpu.timer_enable = False          # 上传期间不需要定时器，减少无关中断

    drawer = FT(cpu, base=0x5B000000, stride=384, size=0x80000)
    buf, rows = render_page(drawer, MenuModel(items=("CANCEL", "ENTER")))
    line0 = buf[: 384 * 48 * 4]                      # 只取第一行
    assert len(line0) % 32 == 0

    # 一行文本的 A 平面要写 73,728 字节，超出 DPU 模型默认的捕获区间
    # （0x11000-0x20000）；临时把区间放宽到整个 0x20800000 块（只影响"记多少"）。
    from k3ii.devices.dpu import find_dpu

    dpu = find_dpu(cpu)
    old_hi = dpu.upload_hi
    dpu.upload_hi = 0x30000
    try:
        res = FirmwareUpload(cpu).push(0x5B000000, n_bytes=len(line0))
    finally:
        dpu.upload_hi = old_hi
    assert res["ret"] is not None, "固件上传函数没有回到返桩"

    want = [int.from_bytes(line0[i:i + 4], "little") for i in range(0, len(line0), 4)]
    got = res["words"]
    assert len(got) >= len(want), "窗口 A 捕获不足：%d < %d" % (len(got), len(want))
    mismatch = [i for i in range(len(want)) if got[i] != want[i]]
    assert not mismatch, "有 %d 个字不一致（首个在 %d）" % (len(mismatch), mismatch[0])