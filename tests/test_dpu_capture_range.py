# -*- coding: utf-8 -*-
"""DPU 捕获区间的回归（k3ii/devices/dpu.py 的 upload_lo/upload_hi）。

这些用例不需要模拟器：直接造一个 DpuDevice，喂它「上传写」，看记账结果。
为什么要专门测：这两个字段是 2026-12-09 为了让「整行文本」的上传能被验证而加的
（默认值仍是任务书指定的 0x11000-0x20000，基线不受影响）。
"""

from k3ii.devices.dpu import COMMIT_OFF, UPLOAD_HI, UPLOAD_LO, DpuDevice


def _dev():
    return DpuDevice()


def test_default_range_is_documented_interval():
    d = _dev()
    assert (d.upload_lo, d.upload_hi) == (UPLOAD_LO, UPLOAD_HI)
    assert d.upload_hi - d.upload_lo > 0


def test_writes_inside_range_are_captured():
    d = _dev()
    d.trace_write(UPLOAD_LO, 0x11223344, 4, 0x024F4D14, 1)
    assert d.hits == 1 and len(d.capture) == 1
    assert d.dropped == 0


def test_writes_beyond_hi_are_not_captured_by_default():
    d = _dev()
    d.trace_write(UPLOAD_HI, 0x1, 4, 0x024F4D14, 1)      # 区间右端（开区间）
    assert d.hits == 0 and d.capture == []


def test_widening_range_captures_more_without_touching_expand_counter():
    d = _dev()
    d.upload_hi = 0x30000                                # 测试里放宽到整块
    d.trace_write(0x20000, 0xAB, 4, 0x024F4D14, 2)       # 字节展开窗口那一段
    assert d.hits == 1 and len(d.capture) == 1
    assert d.expand_writes == 0, "放宽捕获区间不该改变 expand 计数"


def test_expand_window_is_counted_separately():
    d = _dev()
    d.trace_write(0x20000, 0x55, 4, 0x024F4D14, 3)
    assert d.expand_writes == 1 and d.hits == 0


def test_commit_opens_frame_and_finalize_attaches_capture():
    d = _dev()
    d.trace_write(COMMIT_OFF, (2 << 8) | 4, 4, 0x024F4D2C, 10)
    d.trace_write(UPLOAD_LO + 4, 0xDEADBEEF, 4, 0x024F4D50, 11)
    d.finalize()
    assert d.commits == 1 and len(d.frames) == 1
    f = d.frames[0]
    assert (f["n"], f["m"]) == (4, 2)
    assert len(f["capture"]) == 1


def test_reset_keeps_range_but_clears_capture():
    d = _dev()
    d.upload_hi = 0x30000
    d.trace_write(UPLOAD_LO, 1, 4, 0x024F4D14, 1)
    d.reset()
    assert d.capture == [] and d.hits == 0
    assert d.upload_hi == 0x30000, "reset 只清捕获，不该把区间改回默认"
