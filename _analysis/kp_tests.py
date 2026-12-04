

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
