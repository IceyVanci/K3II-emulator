"""DPU（显示控制器）行为模型：影子兼容 / 上传捕获 / 提交成帧 / 快照共存。

为什么要有这组测试：
  §20 把 0x20800000–0x2082FFFF 定位成显示控制器，§29 用零补丁驱动固件自己的上传函数
  0x024F4D14 实测确认了提交寄存器与五个层数据窗口。板级记录一拆三之后，
  「读写必须仍与 shadow 一致」成了硬约束——它是整个 24 项基线不动的前提。

这里钉四件事（对应任务的 A/D 两条）：
  1. 读回与 ShadowDevice 逐字节一致（基线不动的根据）；
  2. 只有 0x20811000–0x2081FFFF 的写会被当成「层数据上传」记录；
  3. 写 0x2080001C 产生一帧，且 (M<<8)|N 被拆出来；
  4. 快照/恢复之后 capture 不崩，且状态能被自证（engine/snapshot.py 会整体 JSON 化设备状态，
     所以本设备不允许在 __dict__ 里塞 CPU 引用——这条测试就是防线）。
"""

import json
import pathlib

from k3ii.board import build_devices, load
from k3ii.devices.dpu import (COMMIT_OFF, IDENT_REGISTERS, UPLOAD_HI,
                              UPLOAD_LO, DpuDevice, find_dpu)
from k3ii.devices.shadow import ShadowDevice
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
from unicorn.arm_const import UC_ARM_REG_PC

BASE = 0x20800000
SIZE = 0x30000
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_dpu_is_declared_in_the_board():
    """板级表必须真的接上 dpu 驱动，而且拆出来的三段首尾相接、不重叠。"""
    b = load("k3ii")
    byname = {d["name"]: d for d in b["devices"]}
    assert byname["dpu"]["base"] == BASE
    assert byname["dpu"]["size"] == SIZE
    devs = build_devices(b)
    dpu = find_dpu(devs)
    assert isinstance(dpu, DpuDevice)
    spans = sorted((d.base, d.base + d.size) for d in devs)
    for (a0, a1), (b0, _b1) in zip(spans, spans[1:]):
        assert a1 <= b0, "设备重叠: 0x%08X" % a1
    # 原记录 0x20070000/0x810000 的三段拆分必须首尾相接，且总长与原记录一致
    assert (0x20070000, 0x20800000) in spans
    assert (0x20830000, 0x20880000) in spans
    seg = [s for s in spans if 0x20070000 <= s[0] < 0x20880000]
    assert sum(a1 - a0 for a0, a1 in seg) == 0x810000, "三段总长必须等于原记录 0x810000"


def test_readback_is_identical_to_shadow():
    """读写行为与 shadow 逐字节一致——这是「基线数字不动」的根据。

    唯一例外：IDENT_REGISTERS 里列出的「硬件常数」（模型假设 H-DPU-3）。
    这些偏移的读值来自模型而不是影子，因此比较时把它们按常数区排除并单独断言。
    允许例外的理由：P-cold 全程对 0x20800000–0x2082FFFF 零访问（实测），
    所以这个例外不可能改变冻结基线；`tests/test_run_profiles.py` 仍在钉基线。
    """
    sh = ShadowDevice("sh", BASE, SIZE)
    dp = DpuDevice("dpu", BASE, SIZE)
    ops = [(0x000000, 0x12345678, 4), (0x0001C, 0x00000202, 4),
           (0x000400, 0xDEADBEEF, 4), (0x000502, 0x000000AB, 2),
           (0x011000, 0xA0000003, 4), (0x018000, 0x0000005A, 1),
           (0x02FFFC, 0xFFFFFFFF, 4)]
    for off, val, size in ops:
        sh.write(off, val, size)
        dp.write(off, val, size)
    got = bytearray(bytes(dp.mem))
    ref = bytearray(bytes(sh.mem))
    for off, val in IDENT_REGISTERS.items():
        assert got[off:off + 4] == (val & 0xFFFFFFFF).to_bytes(4, "little")
        got[off:off + 4] = ref[off:off + 4]      # 常数区不参与逐字节比较
    assert bytes(got) == bytes(ref)
    for off in (0x000000, 0x000004, 0x00001C, 0x000400, 0x011000, 0x018000, 0x02FFFC):
        assert dp.read(off) == sh.read(off)


def test_ident_register_is_a_documented_model_assumption():
    """0x20800514 读作 0x20：模型假设 H-DPU-3，不是固件行为。

    依据：固件 init `0x024F3100` 把它与 0x20 比较，不等就 `mvn r0,#5`（返回 -6）
    并跳过两个内核对象的创建。真机这里报的是 DPU 的 ID/能力值，本项目没有真机，
    只能在**模型侧**给出固件期望的形态；因此这条要当假设看，不是取证结论。
    """
    d = DpuDevice()
    assert d.read(0x514) == 0x20
    d.write(0x514, 0x12345678)          # 只读：写应被忽略
    assert d.read(0x514) == 0x20
    assert d.ident_writes_ignored == 1
    assert bytes(d.mem[0x514:0x518]) == (0x20).to_bytes(4, "little")


def test_upload_window_writes_are_captured():
    """只有 0x20811000–0x2081FFFF 的写算「层数据上传」。"""
    d = DpuDevice()
    d.trace_write(UPLOAD_LO, 0xA0000000, 4, 0x024F4D50, 100)
    d.trace_write(UPLOAD_LO + 4, 0xA0000001, 4, 0x024F4D50, 101)
    d.trace_write(0x12000, 0x0000B000, 2, 0x024F4D58, 102)
    d.trace_write(UPLOAD_HI, 0x11111111, 4, 0x024F4D50, 103)   # 0x20820000：展开窗口
    d.trace_write(0x004, 0x0000CAFE, 4, 0x024F36F8, 104)       # 控制寄存器，不是上传
    assert d.hits == 3
    # 落在本块内但不是「层数据上传」的两种写，分开计数：
    #   0x20820000 = 实测的第 7 个窗口（字节→字展开，描述块 +0x28 是源指针）
    #   0x20800004 = 普通控制寄存器
    assert d.expand_writes == 1
    assert d.other_writes == 1
    assert len(d.capture) == 3
    assert d.capture[0] == (UPLOAD_LO, 0xA0000000, 4, 0x024F4D50, 100)
    assert d.capture[2] == (0x12000, 0x0000B000, 2, 0x024F4D58, 102)
    assert d.window_counts() == {0x11000: 2, 0x12000: 1}


def test_commit_creates_a_frame():
    """写 0x2080001C 产生一帧，(M<<8)|N 拆成 m/n；之后的上传归到这一帧。

    顺序照固件实测（0x024F4D14 的第 7 条指令就是写 0x2080001C，在上传之前）：
    提交 → 上传 A/B/C… → 下一次提交把上一帧封口。
    """
    d = DpuDevice()
    d.trace_write(COMMIT_OFF, (2 << 8) | 3, 4, 0x024F4D2C, 7)
    assert d.commits == 1
    assert len(d.frames) == 1
    f = d.frames[0]
    assert f["value"] == 0x0203
    assert f["n"] == 3 and f["m"] == 2
    assert f["ins"] == 7 and f["pc"] == 0x024F4D2C
    # 提交时还没有上传，帧里是空的；上传先进 pending
    assert f["capture"] == []
    for i in range(3):
        d.trace_write(UPLOAD_LO + i * 4, 0xA0000000 + i, 4, 0x024F4D50, 10 + i)
    assert len(d.capture) == 3
    d.finalize()
    assert [e[1] for e in d.frames[0]["capture"]] == [0xA0000000, 0xA0000001, 0xA0000002]
    assert d.capture == []
    # 第二帧不得混进第一帧的上传
    d.trace_write(COMMIT_OFF, 0x0101, 4, 0x024F4D2C, 30)
    d.trace_write(0x12000, 0x0000B000, 2, 0x024F4D58, 31)
    d.finalize()
    assert len(d.frames) == 2
    assert len(d.frames[0]["capture"]) == 3      # 第一帧没被后来的写污染
    assert len(d.frames[1]["capture"]) == 1
    assert d.frames[1]["n"] == 1 and d.frames[1]["m"] == 1


def test_capture_and_frame_retention_are_bounded():
    """上限只影响「记多少」，不影响被记录的写次数统计。"""
    d = DpuDevice(max_frames=3, max_capture=2)
    for k in range(6):
        d.trace_write(COMMIT_OFF, (k << 8) | k, 4, 0x024F4D2C, k)
        for off, pc in ((UPLOAD_LO, 0x024F4D50), (0x12000, 0x024F4D58),
                        (0x13000, 0x024F4D6C)):
            d.trace_write(off, k, 4, pc, k)
    d.finalize()
    assert d.hits == 18
    assert len(d.frames) == 3
    assert d.frames_dropped == 3
    assert [len(f["capture"]) for f in d.frames] == [2, 2, 2]
    assert d.dropped == 6


def test_router_feeds_pc_and_ins_to_the_device(image):
    """经路由器写：设备拿到 pc/ins，且影子与客户机内存同步（与 shadow 一致）。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    d = find_dpu(cpu)
    assert d is not None
    assert cpu.router.cpu is cpu
    # 把 PC/ins 摆到确定值，才能证明「上下文真的从 Router 传进设备」，
    # 而不是碰巧两边都是 0（第一版就是这么侥幸通过的）。
    pc_now = 0x024F4D2C
    cpu.mu.reg_write(UC_ARM_REG_PC, pc_now)
    cpu.ins = 12345
    # 等价于固件在 0x024F4D2C 写提交、随后在 0x024F4D50 写阵列 A
    cpu.router._on_write(cpu.mu, 17, BASE + COMMIT_OFF, 4, 0x00000202, None)
    cpu.router._on_write(cpu.mu, 17, BASE + UPLOAD_LO, 4, 0xA0000000, None)
    cpu.router._on_write(cpu.mu, 17, BASE + 0x12000, 2, 0x0000B000, None)
    cpu.router.flush()
    assert len(d.frames) == 1
    f = d.frames[0]
    assert f["value"] == 0x0202
    d.finalize()
    assert [e[0] for e in f["capture"]] == [UPLOAD_LO, 0x12000]
    assert f["ins"] == 12345
    assert f["pc"] == pc_now
    assert cpu.mu.reg_read(UC_ARM_REG_PC) == pc_now
    # 客户机读回的就是写进去的值
    assert int.from_bytes(bytes(cpu.mu.mem_read(BASE + UPLOAD_LO, 4)), "little") == 0xA0000000
    assert int.from_bytes(bytes(cpu.mu.mem_read(BASE + COMMIT_OFF, 4)), "little") == 0x00000202


def test_snapshot_roundtrip_keeps_capture(image):
    """快照/恢复后 capture 不崩，且状态自证一致（设备 __dict__ 必须能 JSON 化）。"""
    cpu = Cpu(image, mode="strict", with_devices=True, track_pages=True)
    cpu.run(max_ins=200_000)
    d = find_dpu(cpu)
    d.trace_write(COMMIT_OFF, (2 << 8) | 2, 4, 0x024F4D2C, cpu.ins)
    d.trace_write(UPLOAD_LO, 0xA0000000, 4, 0x024F4D50, cpu.ins)
    d.trace_write(0x12000, 0x0000B000, 2, 0x024F4D58, cpu.ins)
    d.finalize()
    assert len(d.frames[0]["capture"]) == 2
    snap = S.save(cpu, label="dpu")
    fresh, _ = S.restore(image, snap, mode="strict", with_devices=True)
    assert S.verify(fresh, snap) == []
    d2 = find_dpu(fresh)
    assert len(d2.frames) == 1
    assert d2.frames[0]["value"] == 0x0202
    assert len(d2.frames[0]["capture"]) == 2
    # 恢复后继续记录不能崩（decode_state 把 tuple 变回 list，代码不能只认 tuple）
    d2.trace_write(UPLOAD_LO, 0x11111111, 4, 0x024F4D50, 1)
    d2.trace_write(COMMIT_OFF, 0x0101, 4, 0x024F4D2C, 2)
    d2.trace_write(0x12000, 0x22222222, 4, 0x024F4D58, 3)
    d2.finalize()
    assert len(d2.frames) == 2
    assert d2.frames[1]["capture"][0][1] == 0x22222222


def test_exports_json_and_png():
    """dump_json / render_png：导出能落地，尺寸由「窗口 → 行」的约定决定。"""
    d = DpuDevice()
    d.trace_write(COMMIT_OFF, 0x0108, 4, 0x024F4D2C, 0)
    for i in range(8):
        d.trace_write(UPLOAD_LO + i * 4, 0x10 * i, 4, 0x024F4D50, i)
    d.trace_write(0x18000, 0xE0, 1, 0x024F4DD4, 9)
    out = ROOT / "_checkpoints"
    out.mkdir(exist_ok=True)
    jp = str(out / "dpu_selftest.json")
    doc = d.dump_json(jp)
    back = json.loads(open(jp, encoding="utf-8").read())
    assert back["frames"][0]["capture_count"] == 9
    assert doc["counters"]["upload_writes"] == 9
    pp = str(out / "dpu_selftest.png")
    w, h = d.render_png(0, pp, scale=2)
    raw = open(pp, "rb").read()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    # 0x11000 窗口 8 条 × 4 字节 = 32 像素宽；两行 × (8+4) 高，再放大 2 倍
    assert (w, h) == (64, 40)
    assert len(raw) > 64
