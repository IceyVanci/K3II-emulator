# -*- coding: utf-8 -*-
"""E55-5 / E55-6 回归：异常入口 CPSR 掩码 + intno(EXCP) 表（2026-12-16）。

判据（_analysis/m42_semantics_audit.md §2 E55-5/E55-6；QEMU v8.2.0 helper.c:10831–10893 对照）：
  * 入口只 OR 掩码、保留旧 F：SVC → I(0x80)；UDEF → I；PABT/DABT → A|I(0x180)；
    IRQ → A|I(0x180)；FIQ → A|I|F(0x1C0)；BKPT 走 PABT 路径；
  * EXC_TABLE 的键是 Unicorn/QEMU exception_index（5=IRQ、6=FIQ、7=BKPT、13=SMC），
    不是 ARM 异常向量号；旧表把 6 标成 "irq"、缺 5；
  * 真实路径：fatal_exec 的入口 CPSR = 0x20000197（旧 CPSR 0x20000010）；
    SVC 固件向量模式：entry_cpsr == (entry_spsr & ~0x1F) | 0x13 | 0x80（F 保留）。
"""

from k3ii.engine.secondcore import EXC_TABLE, entry_cpsr


def test_entry_cpsr_masks_for_each_exception_class():
    old = 0x20000010   # User/ARM，C=1，I=F=0（m41 在 0x3C 处实测）
    assert entry_cpsr(old, 0x17, 0x180) == 0x20000197   # pabt：A|I（E55-5 旧写 0x200000D7 的 I+F）
    assert entry_cpsr(old, 0x13, 0x80) == 0x20000093    # svc：I（旧写 0x200000D3）
    assert entry_cpsr(old, 0x12, 0x180) == 0x20000192   # IRQ：A|I
    assert entry_cpsr(old, 0x11, 0x1C0) == 0x200001D1   # FIQ：A|I|F
    assert entry_cpsr(old, 0x1B, 0x80) == 0x2000009B    # undef：I
    assert entry_cpsr(old, 0x1B, 0x80) & 0x100 == 0, "undef 不该置 A"


def test_entry_cpsr_preserves_old_flags_and_only_replaces_mode():
    old = 0x600000DF   # System 模式、I=F=1（svc_firmware 首个 SVC 的实测旧 CPSR）
    new = entry_cpsr(old, 0x13, 0x80)
    assert new == 0x600000D3
    assert new & 0x40 == old & 0x40, "SVC 入口要保留旧 F，不能强制置 1"
    assert new & ~0x1F == old & ~0x1F
    assert new & 0x1F == 0x13
    # 旧 F=0 时，SVC 入口不得把 F 置 1
    assert entry_cpsr(0x20000010, 0x13, 0x80) & 0x40 == 0


def test_exc_table_keys_are_exception_index_not_vector_number():
    # QEMU/Unicorn EXCP_*：5=IRQ、6=FIQ、7=BKPT（旧表把 6 标成 "irq"、缺 5）
    assert EXC_TABLE[5][0] == "irq" and EXC_TABLE[5][1] == 0x12
    assert EXC_TABLE[6][0] == "fiq" and EXC_TABLE[6][1] == 0x11
    assert EXC_TABLE[7][0] == "bkpt"
    assert EXC_TABLE[5][2] == 0x00003640   # 向量 0x18 -> 0x3640
    assert EXC_TABLE[6][2] == 0x00003754   # 向量 0x1C -> 0x3754
    # 2=SVC / 3=pabt 的已实测目标不变
    assert EXC_TABLE[2][2] == 0x020B4EC4 and EXC_TABLE[3][2] == 0x00003764


def test_exc_table_masks_match_qemu():
    assert EXC_TABLE[1][4] == 0x80    # UDEF  I
    assert EXC_TABLE[2][4] == 0x80    # SWI   I
    assert EXC_TABLE[3][4] == 0x180   # PABT  A|I
    assert EXC_TABLE[4][4] == 0x180   # DABT  A|I
    assert EXC_TABLE[5][4] == 0x180   # IRQ   A|I
    assert EXC_TABLE[6][4] == 0x1C0   # FIQ   A|I|F
    assert EXC_TABLE[7][4] == 0x180   # BKPT 走 PABT 路径
