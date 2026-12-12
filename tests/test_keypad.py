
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

# ============================================================================
# R05 / M22：按键 → 折叠 → 13 字节状态位（2026-12-13 追加；不删改上文任何测试）
# ============================================================================
#
# 与 _analysis/m22_keys_matrix.py 同一条实测路径（脚本里有完整推导、反汇编出处与边界说明）：
#
#   ① 快路径折叠（真固件）：
#        0x0209CC2C(mode 2) 只读 obj+0x20（资源 0x91）→ status byte5.bit7（0x0209CC40 andne r0,r5,#0x7F）
#        0x0209CC68(mode 3) 只读 obj+0x18（资源 0x42）→ status byte5.bit4（0x0209CC7C andne r0,r5,#0xEF）
#      两种都停在 COLLAPSE_SEND=0x0209CC50，即提交点 0x0209CC4C 的 strb **之后**。
#
#   ② byte5 全量位（真固件 mode 0 的 byte5 组装段）：
#        0x0209CA18 .. 0x0209CA7C 是**直基本块**，r5 由同基本块 0x0209CA04 的 mov r5,#0xff 置位；
#        停在 0x0209CA7C 读 r5，就是 0x0209CB70 的 strb r5,[r0,#5] 要写进 status[5] 的值。
#        进入前需要把 obj+0x30 / obj+0x34 接到资源 0x8F / 0x90
#        （KeyPad._build_object 只接了 mode 2/3 需要的 +0x18/+0x1C/+0x20/+0x38；
#         这两个偏移的出处是 0x0209C210 的装配表）。资源对象本身仍由 KeyPad 按
#         KEY_RESOURCES（C-Core 资源登记表 0x40006944 实测）绑定，本文件不另造地址/掩码。
#
#   ③ 组选通（真固件 selectGroup 0x0209BE68）：旧组 0x0202C874(orr=拉高)、
#      新组 0x0202C85C(bic=拉低) ⇒ 低电平 = 选通。
#
# 零补丁：不写固件镜像、不 patch、不伪造对象/虚表；keypad.py 的常量一个没动。

import unicorn
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4,
                               UC_ARM_REG_R5, UC_ARM_REG_SP)
from k3ii.host.keypad import KEYS, KEY_RESOURCES, OBJ, RETURN, STACK_TOP

M22_BYTE5_ENTRY = 0x0209CA18
M22_BYTE5_STOP = 0x0209CA7C
M22_SELECT_FN = 0x0209BE68
M22_SELECT_STOP = 0x0209BEA0
M22_GROUP_REG = 0xD0002004
M22_GROUP_RES = {0: 0x31, 1: 0x32, 2: 0x33}
M22_GROUP_BIT = {0: 0x08, 1: 0x10, 2: 0x20}     # 0xD0002004 的 bit3/4/5

# 键 -> (状态字节, 状态位)；出处 = 0x0209CA18..0x0209CA78 的六条条件清零
M22_STATUS_BIT = {
    "AF":    (5, 0),
    "S2":    (5, 1),
    "S1":    (5, 4),
    "KEY8F": (5, 5),
    "KEY90": (5, 6),
    "KEY91": (5, 7),
}


def _m22_wire_byte5(pad):
    """把 mode 0 byte5 段还要读的 obj+0x30(0x8F) / obj+0x34(0x90) 接到实测资源对象上。

    只写 KeyPad 自己管理的对象（OBJ 起 0x900 字节），不改固件、不改 GPIO 值。
    """
    pad._put32(OBJ + 0x30, pad.resource(0x8F))
    pad._put32(OBJ + 0x34, pad.resource(0x90))


def _m22_call_at(pad, entry, args=(), r4=None, preset=None, stop_pcs=(), limit=20000):
    """从一个**指定的指令地址**直调固件，命中 stop_pcs 即停；返回寄存器快照。

    退出时把寄存器/CPSR/PC/定时器设置全部还原（同 k3ii/host/fwtext.py 的纪律），
    因此不会影响同一模块里其它测试用的那个 module 级 cpu。
    """
    uc, cpu = pad.uc, pad.cpu
    out = {"stop_at": None, "reason": ""}
    stops = set(stop_pcs)

    def hook(u, address, size, user):
        if address in stops:
            out["stop_at"] = address
            u.emu_stop()

    h = uc.hook_add(unicorn.UC_HOOK_CODE, hook)
    regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4, UC_ARM_REG_R5,
            UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR, UC_ARM_REG_PC)
    saved = {r: uc.reg_read(r) for r in regs}
    saved_t = (cpu.timer_enable, getattr(cpu, "irq_period", 0),
               getattr(cpu, "max_ins", None))
    cpu._pending_irq = None
    cpu._irq_due = False
    cpu._due_irq = None
    cpu._wfi_resume = None
    cpu.timer_enable = False
    cpu.irq_period = 0
    uc.reg_write(UC_ARM_REG_CPSR, saved[UC_ARM_REG_CPSR] | 0x80)
    uc.reg_write(UC_ARM_REG_LR, RETURN)
    uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
    for i, a in enumerate(args[:2]):
        uc.reg_write((UC_ARM_REG_R0, UC_ARM_REG_R1)[i], a)
    if r4 is not None:
        uc.reg_write(UC_ARM_REG_R4, r4)
    for reg, val in (preset or {}).items():
        uc.reg_write(reg, val)
    # 必须先清翻译块缓存，否则停点处的钩子可能已经进了 TB 而不再触发
    # （同 k3ii/host/fwtext.py 的实测结论）。
    try:
        uc.ctl_flush_tb()
    except Exception:
        pass
    cpu.max_ins = cpu.ins + int(limit)
    cpu._stop_reason = ""
    try:
        cpu.run(entry=entry, max_ins=cpu.max_ins)
    except Exception:
        pass
    finally:
        snap = {r: uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R5)}
        out["reason"] = cpu._stop_reason
        uc.hook_del(h)
        for r, v in saved.items():
            uc.reg_write(r, v)
        cpu.timer_enable, cpu.irq_period, cpu.max_ins = saved_t
        out["r0"], out["r5"] = snap[UC_ARM_REG_R0], snap[UC_ARM_REG_R5]
    return out


def _m22_byte5(pad, name=None):
    """让固件自己算一遍 status byte5 的六位（返回值 = 即将被 strb 进 status[5] 的字节）。"""
    _m22_wire_byte5(pad)
    pad.release_all()
    if name:
        pad.press(name)
    pad.clear_status()
    out = _m22_call_at(pad, M22_BYTE5_ENTRY, r4=OBJ,
                       preset={UC_ARM_REG_R5: 0xFF},      # = 0x0209CA04 mov r5,#0xff
                       stop_pcs=(M22_BYTE5_STOP,))
    assert out["stop_at"] == M22_BYTE5_STOP, (
        "byte5 段没走到停点 0x%08X（reason=%r）" % (M22_BYTE5_STOP, out["reason"]))
    return out["r5"]


def _m22_fold_status(pad, mode):
    pad.clear_status()
    r = pad.collapse(mode)
    assert r["stopped_at"] == COLLAPSE_SEND, "折叠没停在提交点之后：%r" % (r["stopped_at"],)
    return r["status"]


def _m22_matrix_baseline(pad, group):
    """把某组的旧位图采样成 0。

    固件 sample() 是**边沿检测**（0x0209BFE8 用 obj+g+0x09 里的旧位图比新旧），
    所以每测一位之前必须先清基线，否则 release/change 会带上一位的残影。
    """
    pad.set_buttons(0, group=group)
    pad.sample(group)


def _m22_select_group(pad, group, prev, level):
    """让真固件 selectGroup(this, group) 去选通，返回选通后的 0xD0002004。"""
    obj2 = OBJ + 0x1000
    for g, rid in M22_GROUP_RES.items():
        pad._put32(obj2 + 0x18 + 4 * g, pad.resource(rid))
    pad._put32(M22_GROUP_REG, level)
    pad.uc.mem_write(obj2 + 8, bytes([prev & 0xFF]))
    out = _m22_call_at(pad, M22_SELECT_FN, args=(obj2, group),
                       stop_pcs=(M22_SELECT_STOP,))
    val = pad._get32(M22_GROUP_REG)
    pad._put32(M22_GROUP_REG, 0)                 # 复原 + 同步板级影子
    assert out["stop_at"] == M22_SELECT_STOP, (
        "selectGroup 没走到停点 0x%08X（reason=%r）" % (M22_SELECT_STOP, out["reason"]))
    return val


# ---- ① 6 个具名键各自的状态位 -------------------------------------------

def test_m22_all_six_named_keys_are_covered():
    """6 个具名键一个不漏地都有状态位映射。"""
    assert set(M22_STATUS_BIT) == set(KEYS)
    assert set(KEYS) == {"AF", "S2", "S1", "KEY8F", "KEY90", "KEY91"}


def test_m22_released_start_is_all_ones(pad):
    """全松开时 byte5 的六位全 1（六个引脚都是高电平）。"""
    assert _m22_byte5(pad, None) == 0xFF


@pytest.mark.parametrize("name", sorted(M22_STATUS_BIT))
def test_m22_each_named_key_has_its_own_status_bit(pad, name):
    """每个具名键：按下 -> status byte5 的**该位**清 0，其余 5 个键的位保持 1。"""
    byte, bit = M22_STATUS_BIT[name]
    assert byte == 5, "已实测的 6 个键全部落在 byte5"
    released = _m22_byte5(pad, None)
    pressed = _m22_byte5(pad, name)
    assert released == 0xFF, "全松开基线应为 0xFF，实测 0x%02X" % released
    want = 0xFF & ~(1 << bit)
    assert pressed == want, (
        "%s 按下后 byte5 应为 0x%02X，实测 0x%02X" % (name, want, pressed))
    for other in M22_STATUS_BIT:
        if other == name:
            continue
        obit = M22_STATUS_BIT[other][1]
        assert (pressed >> obit) & 1 == 1, (
            "%s 按下时把 %s 的位也动了（byte5=0x%02X）" % (name, other, pressed))


def test_m22_six_keys_occupy_six_disjoint_bits(pad):
    """六个键同时按下 = 六位同时清 0 -> byte5 = 0x0C（位 2/3 不属于这六键）。"""
    _m22_wire_byte5(pad)
    pad.release_all()
    for n in M22_STATUS_BIT:
        pad.press(n)
    pad.clear_status()
    out = _m22_call_at(pad, M22_BYTE5_ENTRY, r4=OBJ,
                       preset={UC_ARM_REG_R5: 0xFF}, stop_pcs=(M22_BYTE5_STOP,))
    assert out["stop_at"] == M22_BYTE5_STOP
    mask = 0
    for _b, bit in M22_STATUS_BIT.values():
        mask |= 1 << bit
    want = 0xFF & ~mask
    assert out["r5"] == want, "六键全按 byte5 应为 0x%02X，实测 0x%02X" % (want, out["r5"])
    pad.release_all()
    assert _m22_byte5(pad, None) == 0xFF


# ---- ② 快路径折叠的可见范围（含负结论）---------------------------------

def test_m22_fast_paths_only_see_their_own_resource(pad):
    """负结论钉子：mode 2 只读资源 0x91、mode 3 只读资源 0x42。

    AF / S2 / KEY8F / KEY90 在两条快路径下按下，13 字节状态**一位都不变**。
    这是固件语义（快路径就是「只更新一位」），不是探针没跑到 —— 探针每次都停在
    提交点之后的 COLLAPSE_SEND=0x0209CC50，并且这 4 个键的电平确实翻转了
    （见 test_m22_each_named_key_has_its_own_status_bit 与 test_m22_press_moves_the_gpio_bit）。
    """
    others = [n for n in ("AF", "S2", "KEY8F", "KEY90") if n not in ("S1", "KEY91")]
    assert others == ["AF", "S2", "KEY8F", "KEY90"]
    for mode in (2, 3):
        pad.release_all()
        base = _m22_fold_status(pad, mode)
        for name in others:
            pad.press(name)
            got = _m22_fold_status(pad, mode)
            pad.press(name, False)
            assert got == base, (
                "%s 在 mode %d 下不应改变任何状态位（base=%s got=%s）"
                % (name, mode, base.hex(), got.hex()))


@pytest.mark.parametrize("name,mode,bit", [("S1", 3, 4), ("KEY91", 2, 7)])
def test_m22_fast_path_updates_its_own_status_bit(pad, name, mode, bit):
    """S1(资源 0x42) 走 mode 3 -> byte5.bit4；KEY91(资源 0x91) 走 mode 2 -> byte5.bit7。"""
    pad.release_all()
    base = _m22_fold_status(pad, mode)
    assert base[5] == 0xFF, "全松开时 mode%d 的 byte5 应为 0xFF，实测 0x%02X" % (mode, base[5])
    assert all(v == 0xFF for i, v in enumerate(base) if i != 5), "快路径不应碰其它字节"
    pad.press(name)
    folded = _m22_fold_status(pad, mode)
    assert folded[5] == 0xFF & ~(1 << bit), (
        "%s 走 mode%d 后 byte5 应为 0x%02X，实测 0x%02X"
        % (name, mode, 0xFF & ~(1 << bit), folded[5]))
    assert all(v == 0xFF for i, v in enumerate(folded) if i != 5), "快路径不应碰其它字节"
    pad.release_all()
    assert _m22_fold_status(pad, mode)[5] == 0xFF, "松开后该位必须回到 1"


@pytest.mark.parametrize("name,mode", [("AF", 2), ("AF", 3), ("S2", 2), ("S2", 3),
                                       ("KEY8F", 2), ("KEY90", 3)])
def test_m22_press_moves_the_gpio_bit_seen_by_the_byte5_block(pad, name, mode):
    """按下确实把该键的 GPIO 位拉低（低=按下），而块预算出的 byte5 也跟着变。"""
    rid = KEYS[name]
    addr, mask = KEY_RESOURCES[rid]
    pad.release_all()
    assert pad.level(addr, mask) == 1
    pad.press(name)
    assert pad.level(addr, mask) == 0, "按下后该位必须是 0（低电平）"
    assert _m22_byte5(pad, name) == 0xFF & ~(1 << M22_STATUS_BIT[name][1])
    pad.release_all()
    assert pad.level(addr, mask) == 1


# ---- ③ 24 位矩阵可寻址性 ------------------------------------------------

def test_m22_matrix_24_bits_are_addressable(pad):
    """3 组 × 8 位逐位置 1：固件 sample() 必须报出同一位（否则记不可寻址）。"""
    for g in range(3):
        _m22_matrix_baseline(pad, g)
    for g in range(3):
        for b in range(8):
            pad.set_buttons(1 << b, group=g)
            s = pad.sample(g)
            try:
                assert s["returned"] is True
                assert s["current"] == 1 << b, (
                    "组%d 位%d：current=0x%02X" % (g, b, s["current"]))
                assert s["press"] == 1 << b
                assert s["release"] == 0
                assert s["change"] == 1 << b
            finally:
                _m22_matrix_baseline(pad, g)


def test_m22_matrix_groups_do_not_cross_talk(pad):
    """只设组 g 的某一位时，其它两组的位图必须仍是 0。"""
    for g in range(3):
        for b in range(8):
            pad.set_buttons(1 << b, group=g)
            for o in range(3):
                if o == g:
                    continue
                assert pad.sample(o)["current"] == 0, (
                    "组%d 位%d 串到了组%d" % (g, b, o))
            for o in range(3):
                _m22_matrix_baseline(pad, o)


# ---- ④ 组选通 0x31/0x32/0x33 可寻址性 -----------------------------------

@pytest.mark.parametrize("group", [0, 1, 2])
def test_m22_group_strobe_bit_is_addressable(pad, group):
    """0x31/0x32/0x33 -> 0xD0002004 的 bit3/4/5，低有效（当选通 = 拉低）。"""
    rid = M22_GROUP_RES[group]
    assert KEY_RESOURCES[rid][0] == M22_GROUP_REG
    assert KEY_RESOURCES[rid][1] == M22_GROUP_BIT[group]
    prev = (group + 1) % 3
    # 从「三组全高」出发：固件必须把**新组**的位拉低
    from_high = _m22_select_group(pad, group, prev, 0x38)
    assert from_high & M22_GROUP_BIT[group] == 0, (
        "组%d 选通后 0x%02X 的 bit%d 没被拉低（0xD0002004=0x%08X）"
        % (group, rid, {0: 3, 1: 4, 2: 5}[group], from_high))
    assert (from_high & ~M22_GROUP_BIT[group]) == (0x38 & ~M22_GROUP_BIT[group]), (
        "组%d 选通时不许动别的位（0x%08X）" % (group, from_high))
    # 从「三组全低」出发：固件必须把**旧组**的位拉高
    from_low = _m22_select_group(pad, group, prev, 0x00)
    assert from_low == M22_GROUP_BIT[prev], (
        "旧组%d 应被拉高（0xD0002004=0x%08X）" % (prev, from_low))

