
"""按键矩阵模块（k3ii/host/keypad.py）的验收。

它验证的是「固件自己的按键采样链路是通的」：
我们只在缺失段里补一个返回位图的桩，边沿检测由固件代码完成。
"""

import pathlib

import pytest

from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad, GROUP_COUNT, STUB_ENTRY, MISSING_SEGMENT

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"


@pytest.fixture(scope="module")
def cpu():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    c, _ = S.restore(IMAGE.read_bytes(), S.read(str(SNAP)),
                     mode="strict", with_devices=True)
    return c


@pytest.fixture()
def pad(cpu):
    p = KeyPad(cpu)
    p.set_buttons(0)
    return p


def test_stub_is_written_into_the_missing_segment(pad):
    """桩必须在 0x010026D8——固件唯一读开关的地方。"""
    import struct
    raw = bytes(pad.uc.mem_read(STUB_ENTRY, 12))
    ldr, bx, mask = struct.unpack("<III", raw)
    assert ldr == 0xE59F0000     # ldr r0,[pc,#0]
    assert bx == 0xE12FFF1E      # bx lr
    assert mask == 0


def test_set_buttons_updates_the_literal(pad):
    import struct
    pad.set_buttons(0b1010)
    assert struct.unpack("<I", bytes(pad.uc.mem_read(STUB_ENTRY + 8, 4)))[0] == 0b1010


def test_first_sample_reports_all_pressed(pad):
    """首次采样时旧状态为 0，所以按下的位全是 press。"""
    pad.set_buttons(0b00000101)
    r = pad.sample(0)
    assert r["returned"] is True
    assert r["current"] == 0b00000101
    assert r["press"] == 0b00000101
    assert r["release"] == 0
    assert r["change"] == 0b00000101


def test_release_is_detected_by_firmware(pad):
    """位图从 0b101 变成 0b100：固件必须报出「SW0 松开」。"""
    pad.set_buttons(0b00000101)
    pad.sample(0)
    pad.set_buttons(0b00000100)
    r = pad.sample(0)
    assert r["current"] == 0b00000100
    assert r["release"] == 0b00000001
    assert r["press"] == 0
    assert r["change"] == 0b00000001


def test_holding_reports_no_events(pad):
    pad.set_buttons(0b00000011)
    pad.sample(0)
    r = pad.sample(0)
    assert r["press"] == 0 and r["release"] == 0 and r["change"] == 0


def test_poll_covers_three_groups(pad):
    """固件 poll 里 cmp r4,#3，正好 3 组。"""
    assert GROUP_COUNT == 3
    for g, r in pad.poll():
        assert 0 <= g < 3
        assert r["returned"] is True


def test_missing_segment_constant(pad):
    assert MISSING_SEGMENT == 0x01000000

# ---- A-0：按组位图 + GPIO 电平 + 真实折叠代码 ----------------------------

from k3ii.host.keypad import (BIT_S1, BIT_91, GPIO_DEFAULT, GPIO_BASE,
                              STATUS_LEN, COLLAPSE_SEND)


def test_group_bitmaps_are_independent(pad):
    """三组各有自己的位图：模拟器代行「组选通」的职责。"""
    pad.set_buttons(0x15, group=0)
    pad.set_buttons(0x22, group=1)
    pad.set_buttons(0x90, group=2)
    got = [pad.sample(g)["current"] for g in range(3)]
    assert got == [0x15, 0x22, 0x90]


def test_group_index_is_validated(pad):
    with pytest.raises(ValueError):
        pad.set_buttons(1, group=3)
    with pytest.raises(ValueError):
        pad.sample(9)


def test_bind_resource_rejects_address_outside_gpio_page(pad):
    with pytest.raises(ValueError):
        pad.bind_resource(BIT_S1[0], 0x20000000, 0x1)


def test_resource_object_layout_is_what_firmware_expects(pad):
    """0x0202C88C 读的是 [[resobj+0x10]] 与 [resobj+0x24]。"""
    obj = pad.bind_resource(BIT_S1[0], GPIO_DEFAULT, 0x4000)
    addr = int.from_bytes(bytes(pad.uc.mem_read(obj + 0x10, 4)), "little")
    mask = int.from_bytes(bytes(pad.uc.mem_read(obj + 0x24, 4)), "little")
    assert addr == GPIO_DEFAULT
    assert mask == 0x4000


def test_status_starts_all_ones(pad):
    pad.clear_status()
    assert pad.status() == b"\xff" * STATUS_LEN


def test_collapse_mode3_tracks_s1_level(pad):
    """真固件 0x0209CC68：S1(资源 0x42) 电平 -> 状态 byte5.bit4。"""
    pad.bind_resource(BIT_S1[0], GPIO_DEFAULT, 0x4000)
    pad.set_resource(BIT_S1[0], 0)
    r = pad.collapse(3)
    assert r["stopped_at"] == COLLAPSE_SEND
    assert r["bit"] == 0
    assert r["status"][5] == 0xEF

    pad.set_resource(BIT_S1[0], 1)
    r = pad.collapse(3)
    assert r["bit"] == 1
    assert r["status"][5] == 0xFF


def test_collapse_mode2_tracks_91_level(pad):
    """真固件 0x0209CC2C：资源 0x91 电平 -> 状态 byte5.bit7。"""
    pad.bind_resource(BIT_91[0], GPIO_DEFAULT, 0x0002)
    pad.set_resource(BIT_91[0], 0)
    assert pad.collapse(2)["status"][5] == 0x7F
    pad.set_resource(BIT_91[0], 1)
    assert pad.collapse(2)["status"][5] == 0xFF


def test_collapse_bits_do_not_disturb_each_other(pad):
    pad.bind_resource(BIT_S1[0], GPIO_DEFAULT, 0x4000)
    pad.bind_resource(BIT_91[0], GPIO_DEFAULT, 0x0002)
    pad.set_resource(BIT_S1[0], 1)
    pad.set_resource(BIT_91[0], 0)
    pad.collapse(3)
    assert pad.collapse(2)["status"][5] == 0x7F      # bit4 保留, bit7 清掉
    pad.set_resource(BIT_S1[0], 0)
    pad.set_resource(BIT_91[0], 1)
    pad.collapse(3)
    assert pad.collapse(2)["status"][5] == 0xEF      # bit4 清掉, bit7 保留


def test_collapse_unsupported_modes_raise(pad):
    """mode 0/1 需要 CMatrixSwitchService 等 C-Core 对象，故意不假装支持。"""
    for mode in (0, 1, 4):
        with pytest.raises(NotImplementedError):
            pad.collapse(mode)


def test_gpio_page_is_the_measured_board_device(pad):
    """GPIO 页用的是板级表里已有的 gpio 设备（0xD0002000），不是新造一页。"""
    assert GPIO_BASE == 0xD0002000
    assert GPIO_DEFAULT == 0xD000200C
    assert pad._gpio_device() is not None, "板级表里应该已经有覆盖 0xD0002000 的设备"


def test_default_resources_match_the_measured_registry(pad):
    """资源对象默认按【实测】的登记表绑定，不需要调用方再猜地址。"""
    from k3ii.host.keypad import KEY_RESOURCES
    for rid, (addr, mask) in KEY_RESOURCES.items():
        obj = pad.resource(rid)
        assert pad._get32(obj + 0x10) == addr, "id 0x%03X 地址不符" % rid
        assert pad._get32(obj + 0x24) == mask, "id 0x%03X 掩码不符" % rid


def test_s1_uses_the_real_s1_register_and_mask(pad):
    """S1 = 资源 0x42 = 0xD000200C 的 bit4（实测登记表）。"""
    from k3ii.host.keypad import KEY_RESOURCES
    assert KEY_RESOURCES[0x42] == (0xD000200C, 0x10)
    pad.set_resource(0x42, 0)
    assert pad.collapse(3)["status"][5] == 0xEF
    pad.set_resource(0x42, 1)
    assert pad.collapse(3)["status"][5] == 0xFF


def test_s2_and_af_share_one_register(pad):
    """S2 = 0xA1 = 0xD0002054 bit1；AF = 0xA0 = 同寄存器 bit0（实测）。"""
    from k3ii.host.keypad import KEY_RESOURCES
    assert KEY_RESOURCES[0xA0] == (0xD0002054, 0x01)
    assert KEY_RESOURCES[0xA1] == (0xD0002054, 0x02)
    pad.set_resource(0xA0, 1)
    assert pad._get32(0xD0002054) & 0x01 == 0x01
    pad.set_resource(0xA1, 1)
    assert pad._get32(0xD0002054) & 0x02 == 0x02
    assert pad._gpio_device().word(0x54) & 0x03 == 0x03, "板级设备影子必须同步"



# ---- 具名按键层（2026-12-05 新增）------------------------------------

def test_named_keys_reuse_the_measured_resource_ids():
    """KEYS 里的每个名字都必须落在实测的资源 id 表里，不许另造一套编号。"""
    from k3ii.host.keypad import KEYS, KEY_RESOURCES
    assert set(KEYS) == {"AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"}
    for name, rid in KEYS.items():
        assert rid in KEY_RESOURCES, "%s -> 0x%02X 不在实测表里" % (name, rid)


def test_press_clears_the_gpio_bit_because_low_means_pressed(pad):
    """按下 = 电平拉低。这一条专门防「写反极性」。"""
    from k3ii.host.keypad import KEYS
    pad.release_all()
    assert pad.pressed("AF") == 0
    pad.press("AF")
    obj = pad.resource(KEYS["AF"])
    addr = pad._get32(obj + 0x10)
    mask = pad._get32(obj + 0x24)
    assert addr == 0xD0002054 and mask == 0x01
    assert pad.level(addr, mask) == 0, "按下后该位必须是 0（低电平）"
    assert pad.pressed("AF") == 1
    pad.press("AF", False)
    assert pad.pressed("AF") == 0
    assert pad.level(addr, mask) == 1


def test_release_all_clears_every_named_key(pad):
    from k3ii.host.keypad import KEYS
    for name in KEYS:
        pad.press(name)
    assert all(pad.pressed(n) == 1 for n in KEYS)
    pad.release_all()
    assert all(pad.pressed(n) == 0 for n in KEYS)


def test_unknown_key_name_is_rejected(pad):
    import pytest
    with pytest.raises(KeyError):
        pad.press("NOPE")
    with pytest.raises(KeyError):
        pad.pressed("NOPE")


def test_cli_key_argument_parser():
    """命令行 --key 只接受 NAME=0|1，且 NAME 必须是 AF/S2/S1。"""
    from k3ii.cli.keys import parse_key_args, CORE_KEYS
    assert parse_key_args([]) == []
    assert parse_key_args(["AF=1", "S1=0"]) == [("AF", 1), ("S1", 0)]
    assert set(CORE_KEYS) == {"AF", "S2", "S1"}
    import pytest
    for bad in ("AF", "NOPE=1", "AF=2", "AF=x"):
        with pytest.raises(SystemExit):
            parse_key_args([bad])
