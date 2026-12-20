"""ARMv7 语义自检（0-E）。

来源：GFX 在 86cb0997 这一轮补齐了一批 ARMv7 通用语义（ThumbEE、LDRT/STRT、
Data Abort 基址恢复、Prefetch Abort 后代码缓存失效）。
见 docs/PENTAX-K3II-GFX借鉴分析-2026-11-29.md §3。

这里的目的是给"引擎层"一套**与 K-3 II 固件无关**的验收标准：
固件跑得通不代表语义对，因为固件可能根本没走到那条路径。

注意：本模拟器全程运行在 PL1（SVC/IRQ），不会进 EL0，
所以 LDRT/STRT 与普通 LDR/STR 在**可观测结果上**等价，
这里能测的只是"它们不会触发异常且数据正确"。
"""

import pytest

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_FPEXC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3)

from k3ii.engine.cpu import Cpu

SCRATCH = 0x0F000000
DATA = 0x40000000
BX_LR = 0xE12FFF1E


def _exec(image, word, setup=None):
    """在 SCRATCH 上执行 [word, bx lr]，返回 (r0, r1, r2, r3)，异常向上抛。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    uc = cpu.mu
    uc.mem_map(SCRATCH, 0x1000)
    uc.mem_write(SCRATCH, word.to_bytes(4, "little") + BX_LR.to_bytes(4, "little"))
    # DATA 落在 DRAM（0x40000000 起），构造 Cpu 时已经映射好，不能重复 mem_map
    uc.mem_write(DATA, bytes.fromhex("1122334455667788"))
    uc.reg_write(UC_ARM_REG_R1, DATA)
    cpu._probing = True
    try:
        if setup:
            setup(uc)
        uc.emu_start(SCRATCH, 0, 0, 2)
        return tuple(uc.reg_read(r) for r in
                     (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3))
    finally:
        cpu._probing = False


def test_ldrt_executes(image):
    """非特权加载。PL1 下与 LDR 等价，但必须不 fault、数据正确。"""
    r0, r1, _, _ = _exec(image, 0xE4910000)
    # 内存里是字节 11 22 33 44，小端 32 位读出来是 0x44332211
    assert r0 == 0x44332211
    assert r1 == DATA          # T 形态是 P=0,W=0，不回写基址


def test_strt_executes(image):
    """非特权存储。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    uc = cpu.mu
    uc.mem_map(SCRATCH, 0x1000)
    uc.mem_write(SCRATCH, (0xE4810000).to_bytes(4, "little") + BX_LR.to_bytes(4, "little"))
    uc.mem_write(DATA, bytes(8))
    uc.reg_write(UC_ARM_REG_R0, 0xAABBCCDD)
    uc.reg_write(UC_ARM_REG_R1, DATA)
    cpu._probing = True
    try:
        uc.emu_start(SCRATCH, 0, 0, 2)
        assert bytes(uc.mem_read(DATA, 4)) == (0xAABBCCDD).to_bytes(4, "little")
    finally:
        cpu._probing = False


def test_ldrd_and_strd(image):
    """64 位成对访存：RTOS 的上下文保存会用。"""
    _, _, r2, r3 = _exec(image, 0xE1C120D0)     # ldrd r2,r3,[r1]
    assert (r2, r3) == (0x44332211, 0x88776655)


def test_ldrex_strex_basic(image):
    """独占访问：没有前置 LDREX 时 STREX 必须失败（返回 1）。"""
    _, _, r2, _ = _exec(image, 0xE1912F9F)      # ldrex r2,[r1]
    assert r2 == 0x44332211
    _, _, r2b, _ = _exec(image, 0xE1812F93)     # strex r2,r3,[r1]
    assert r2b == 1, "没有配对的 LDREX 时 STREX 必须报失败"


def test_vfp_traps_when_fpexc_disabled(image):
    """惰性 VFP：FPEXC.EN=0 时执行 VFP 指令必须触发异常，不能静默执行。

    这条在真机上是 OS 用来做惰性上下文保存的机制。如果模拟器悄悄执行了，
    "固件以为 FPU 没开" 这类 bug 就永远查不出来。
    """
    def disable_fp(uc):
        uc.reg_write(UC_ARM_REG_FPEXC, 0)

    with pytest.raises(Exception):
        _exec(image, 0xEE000A10, setup=disable_fp)   # vmov s0, r0


def test_vfp_executes_once_firmware_enables_the_fpu(image):
    """FPEXC.EN=1 时 unicorn **真的会执行** VFP 指令（实测 vadd/vldr/vstmia/vld1.32 全过）。

    这条是为了防止再把「惰性 VFP 的陷入」误当成「模拟器不支持 FPU」：
    2026-12-04 凌晨就犯过这个错 —— 在没打开 FPEXC 的情况下测了五条 VFP 指令，
    全部 UC_ERR_INSN_INVALID，于是错误地得出「unicorn 不支持 VFP」的结论。
    实际原因是 ARM 的惰性 VFP 语义（FPEXC.EN=0 时 VFP 必须陷入），
    而启动检查点里 FPEXC 本来就是 0x40000000。
    """
    cpu = Cpu(image, mode="strict", with_devices=True)
    uc = cpu.mu
    uc.mem_map(SCRATCH, 0x1000)
    uc.mem_write(SCRATCH, (0xEE300A00).to_bytes(4, "little") + BX_LR.to_bytes(4, "little"))
    uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    cpu._probing = True
    try:
        uc.emu_start(SCRATCH, 0, 0, 2)   # 不抛异常即为通过
    finally:
        cpu._probing = False
    """取指到未映射地址必须显式报错，不能静默返回 0 继续跑。"""
    cpu = Cpu(image, mode="strict", with_devices=True)
    with pytest.raises(Exception):
        cpu.mu.emu_start(0x0BAD0000, 0, 0, 1)


def test_firmware_really_executes_thumb(image):
    """固件里确实有 Thumb 代码（约 0.37%），这条防止把执行模型当成纯 ARM。

    实测：首次进入 Thumb 在 ins=148,851、PC=0x02712984；
    20M 条里 73,498 条处于 Thumb 状态。
    """
    from unicorn import UC_HOOK_CODE
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.timer_enable = True
    seen = {"n": 0, "first": None}

    def on(uc, address, size, user):
        if uc.reg_read(UC_ARM_REG_CPSR) & 0x20:
            seen["n"] += 1
            if seen["first"] is None:
                seen["first"] = address

    h = cpu.mu.hook_add(UC_HOOK_CODE, on)
    cpu.run(max_ins=200_000)
    cpu.mu.hook_del(h)
    assert seen["n"] > 0, "固件应该执行到 Thumb 代码；一条都没有说明执行模型或镜像出了问题"
    assert seen["first"] is not None
