# -*- coding: utf-8 -*-
"""m46：矩阵导航键（4WU/4WD/4WL/4WR/4WOK）+ MENU 的菜单按键接线。

证据：`_analysis/m46_matrix_menu_keys.md`：
  * 名字：CSwitchTestMode 的固件打印名 0x00=4WOK / 0x01=4WL / 0x02=4WR / 0x03=4WU / 0x04=4WD
    （group0 bit0..4；d_keysemantics.md §2.1 / §3）；组/位回镜像 0x020BE3F0 核。
  * 动作：官方手册 PDF p.11（OK button (E) confirm；Four-way controller move the cursor；
    MENU button (F) while displayed return to previous screen）。
  * 接在宿主演示菜单上仍是界面演示（未实机验证，映射属推断）——见 fwmenu.KEY_SEMANTICS_NOTE。
"""

import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = ROOT / "_checkpoints" / "boot.k3s"
IMAGE = ROOT / "_analysis" / "p0_image.bin"


# ---- 键名 / 组位 / 标签 -------------------------------------------------
def test_matrix_keys_come_from_firmware_group0_bits():
    from k3ii.host.keypad import GROUP_COUNT, MATRIX_KEYS
    assert GROUP_COUNT == 3
    assert MATRIX_KEYS == {"4WOK": (0, 0), "4WL": (0, 1), "4WR": (0, 2),
                           "4WU": (0, 3), "4WD": (0, 4),
                           "LIVE": (0, 7)}   # m50：--realscreen 的宿主演示入口（开关 0x06）


def test_matrix_key_table_matches_image_switch_table():
    """有镜像就连回固件开关表 0x020BE3F0 核一遍：id 0x00..0x04 = group0 / bit0..4；0x06 = group0 / bit7。"""
    if not IMAGE.exists():
        pytest.skip("缺少 _analysis/p0_image.bin")
    import struct
    img = IMAGE.read_bytes()
    base = 0x02000000
    tbl = 0x020BE3F0
    from k3ii.host.keypad import MATRIX_KEYS
    sid_of = {"4WOK": 0x00, "4WL": 0x01, "4WR": 0x02, "4WU": 0x03, "4WD": 0x04,
              "LIVE": 0x06}
    for name, (group, bit) in MATRIX_KEYS.items():
        g, mask = struct.unpack_from("<II", img, tbl - base + sid_of[name] * 8)
        assert (g, mask) == (group, 1 << bit), (name, g, mask)
    # 固件打印的名字串也在镜像里
    for s in (b"4WOK", b"4WL", b"4WR", b"4WU", b"4WD", b"LIVE"):
        assert s in img, s


def test_keylabels_matrix_labels_keep_firmware_names():
    from k3ii.host.keypad import MATRIX_KEYS
    from k3ii.ui import keylabels as KL
    assert KL.NAV_KEY_ORDER == ("4WU", "4WD", "4WL", "4WR", "4WOK")
    assert KL.FWMENU_KEY_ORDER == KL.KEY_ORDER + KL.NAV_KEY_ORDER
    assert KL.REALSCREEN_KEY_ORDER == KL.KEY_ORDER + ("LIVE", "PLAY", "4WU", "4WD", "4WL", "4WR", "4WOK")
    assert "LIVE" not in KL.NAV_KEY_ORDER, "LIVE 不是四向导航键，不进 --camera 菜单条"
    assert "PLAY" not in KL.MATRIX_LABELS, "PLAY 是宿主演示键（不进固件矩阵）"; assert "PLAY" not in KL.KEY_LABELS
    assert KL.MATRIX_LABELS["LIVE"] == "LIVE"
    assert set(KL.MATRIX_LABELS) == set(MATRIX_KEYS)
    for name in KL.NAV_KEY_ORDER:
        assert KL.MATRIX_LABELS[name].startswith(name), name
    # m44 的 6 个直读键标签不变
    assert KL.KEY_LABELS["KEY8F"] == "DISP" and KL.KEY_LABELS["KEY90"] == "MENU"
    assert "KEY91" not in KL.MATRIX_LABELS, "0x21 未定名，不许拿矩阵键名安到它头上"


def test_direct_key_modes_are_the_two_verified_fast_paths():
    from k3ii.host.keypad import KEYS
    from k3ii.ui.input import DIRECT_KEY_MODES
    assert DIRECT_KEY_MODES == {"KEY91": 2, "S1": 3}
    for name in DIRECT_KEY_MODES:
        assert name in KEYS
    # 其余 4 个直读键没有已验证快路径 → 不在表里（不拿 mode 2 冒充）
    assert set(DIRECT_KEY_MODES) < set(KEYS)


# ---- InputBridge：矩阵键走固件采样 0x0209BFE8（先用假 pad 钉调用序列）----
class FakePad:
    def __init__(self):
        self.calls = []
        self.masks = {0: 0, 1: 0, 2: 0}
        self.current = {0: 0, 1: 0, 2: 0}

    def set_buttons(self, mask, group=None):
        self.calls.append(("set_buttons", mask, group))
        self.masks[group] = mask & 0xFF

    def sample(self, group=0):
        old, new = self.current[group], self.masks[group]
        self.calls.append(("sample", group, new))
        self.current[group] = new
        return {"current": new, "press": new & ~old & 0xFF,
                "release": old & ~new & 0xFF, "change": old ^ new,
                "returned": True, "mask": new}


class FakeSession:
    def __init__(self, machine="m"):
        self._machine = machine

    def machine(self):
        return self._machine

    def call(self, fn, *args, **kwargs):
        return fn(*args, **kwargs)


def test_inputbridge_tap_matrix_goes_through_sample_edges():
    from k3ii.ui.input import InputBridge
    pad = FakePad()
    br = InputBridge(FakeSession(), pad_factory=lambda m: pad)
    r = br.tap_matrix("4WU")
    assert r["name"] == "4WU" and r["group"] == 0 and r["bit"] == 3 and r["mask"] == 0x08
    assert r["down"]["press"] == 0x08 and r["down"]["current"] == 0x08
    assert r["up"]["release"] == 0x08 and r["up"]["current"] == 0
    assert r["baseline"]["current"] == 0
    assert [c[0] for c in pad.calls] == ["set_buttons", "sample"] * 3
    assert br.dirty is False, "采样不改 13 字节状态、不置 dirty"
    assert br.samples == 3 and br.presses == 2
    assert pad.masks == {0: 0, 1: 0, 2: 0}, "结束后三组位图都清回 0"


def test_inputbridge_tap_matrix_rejects_unknown_key():
    from k3ii.ui.input import InputBridge
    br = InputBridge(FakeSession(), pad_factory=lambda m: FakePad())
    with pytest.raises(KeyError):
        br.tap_matrix("KEY91")
    with pytest.raises(KeyError):
        br.tap_matrix("S1")


@pytest.fixture(scope="module")
def restored_cpu():
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    from k3ii.engine import snapshot as S
    c, _ = S.restore(IMAGE.read_bytes(), S.read(str(SNAP)),
                     mode="strict", with_devices=True)
    return c


def test_inputbridge_tap_matrix_uses_real_firmware_sample(restored_cpu):
    """真固件 CMatrixSwitchService（0x0209BFE8）：4WU→bit3、4WOK→bit0、4WD→bit4 的 press/release。"""
    from k3ii.host.keypad import KeyPad
    from k3ii.ui.input import InputBridge

    class Ses:
        def machine(self):
            return restored_cpu

        def call(self, fn, *a, **k):
            return fn(*a, **k)

    br = InputBridge(Ses(), pad_factory=lambda m: KeyPad(m))
    for name, bit in (("4WU", 3), ("4WOK", 0), ("4WD", 4), ("4WL", 1), ("4WR", 2),
                      ("LIVE", 7)):
        r = br.tap_matrix(name)
        assert r["down"]["returned"] is True and r["up"]["returned"] is True
        assert r["down"]["press"] == 1 << bit, (name, r["down"])
        assert r["up"]["release"] == 1 << bit, (name, r["up"])
        assert r["down"]["current"] == 1 << bit and r["up"]["current"] == 0
    assert br.dirty is False and br.samples == 18


def test_sample_restores_continuation_registers_after_auto_runs():
    """v34.2：3 次 auto run 后 sample() 不得破坏继续执行寄存器（旧行为→下一 run PC=0x40A01804 无效指令）。"""
    if not SNAP.exists() or not IMAGE.exists():
        pytest.skip("缺少启动检查点或解码镜像")
    from k3ii.ui.session import load_checkpoint_machine
    from k3ii.ui.input import InputBridge
    from k3ii.host.keypad import KeyPad
    from unicorn import arm_const as A

    cpu = load_checkpoint_machine()
    for _ in range(3):
        cpu.resume(cpu.ins + 100_000)

    names = ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9",
             "R10", "R11", "R12", "SP", "LR", "PC", "CPSR")
    before = {n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_" + n)) for n in names}
    sched_names = ("_pending_irq", "_irq_due", "_due_irq", "_wfi_resume", "_cpsr_pending", "_stop_reason")
    before_sched = {n: getattr(cpu, n, None) for n in sched_names}
    assert before_sched["_pending_irq"] is not None, "该状态下确有已锁存 IRQ，才能验到还原"

    class _Ses:
        def machine(self):
            return cpu
        def call(self, fn, *a, **k):
            return fn(*a, **k)

    br = InputBridge(_Ses(), pad_factory=lambda m: KeyPad(m))
    r = br.tap_matrix("4WD")
    assert r["down"]["press"] == 0x10 and r["up"]["release"] == 0x10
    after = {n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_" + n)) for n in names}
    assert after == before, "sample() 必须还原全部 GPR/LR/SP/PC/CPSR"
    after_sched = {n: getattr(cpu, n, None) for n in sched_names}
    assert after_sched == before_sched, "sample() 必须还原已锁存 IRQ/WFI/CPSR/stop_reason 现场"

    st = cpu.resume(cpu.ins + 100_000)
    assert st.get("error") is None, st.get("error")
    assert st.get("stop_reason") == "max-instructions"


# ---- 菜单源：新绑定 / 旧绑定删除 ---------------------------------------
def test_old_menu_bindings_are_removed():
    from k3ii.ui.screen import FirmwareMenuSource
    assert not hasattr(FirmwareMenuSource, "KEYMAP")
    assert not hasattr(FirmwareMenuSource, "ENTER_KEY")
    assert not hasattr(FirmwareMenuSource, "BACK_KEY")
    assert FirmwareMenuSource.MOVE_KEYS == {"4WU": -1, "4WD": +1}
    assert FirmwareMenuSource.OK_KEY == "4WOK"
    assert FirmwareMenuSource.MENU_KEY == "KEY90"


def test_menu_key_semantics_are_marked_as_inferred_host_demo():
    from k3ii.ui import fwmenu
    from k3ii.ui.screen import FirmwareMenuSource
    note = fwmenu.KEY_SEMANTICS_NOTE
    assert "手册" in note and "推测" in note and "未验证" in note
    doc = FirmwareMenuSource.handle_key.__doc__ or ""
    for word in ("4WU", "4WD", "4WOK", "KEY90", "手册", "推测"):
        assert word in doc, word


def test_app_and_run_ui_wire_matrix_keys_into_fwmenu():
    app_src = (ROOT / "k3ii" / "ui" / "app.py").read_text(encoding="utf-8")
    assert "MATRIX_LABELS" in app_src and "DIRECT_KEY_MODES" in app_src
    assert "tap_matrix" in app_src and "key_order" in app_src
    run_src = (ROOT / "run_ui.py").read_text(encoding="utf-8")
    assert "FWMENU_KEY_ORDER" in run_src and '"key_order"' in run_src
    assert "KEY90/91" not in run_src and "KEY90/KEY91" not in run_src
