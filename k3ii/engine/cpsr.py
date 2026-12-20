"""MSR -> CPSR 语义修补（Unicorn Cortex-A9/A8 缺陷的工作区）。

实测缺陷（_analysis/probe_msr_bug.py，微测可复现）：

    mrs/msr 序列 msr cpsr_c, #0x13（应把 I、F 都清 0）在 Unicorn 2.1.4 上：

        CPU 模型    进入 CPSR   执行后 CPSR   结论
        Cortex-A9   0x000001D3  0x00000153    F 位没清（应为 0x00000113）
        Cortex-A8   0x000001D3  0x00000153    F 位没清
        Cortex-A15  0x000001D3  0x00000113    正确
        Cortex-A7   0x000001D3  0x00000113    正确

    K-3 II 因为 MIDR 门禁（要求 0xC090）**必须**用 A9，所以必然踩这个缺陷。
    后果不是「小偏差」：T-Kernel 的内存分配入口 0x0212E91C 在 0x0212E9BC 做
    tst r4,#0xC0（r4 = 进入内核时的旧 CPSR），F 一直是 1 → 恒返回 E_CTX(0xFFE70000)
    → 上层拿到 NULL 并解引用 → data abort → 固件进降级循环、永久关中断。

    修补前：100 万条指令内必崩；修补后：同一处分配返回 0x40B20968（落在区域 2 池内），
    固件一路推进到 95 万条之后才撞上真正未建模的外设。

做法：静态扫出所有 MSR CPSR 站点，在执行前后按 ARM 语义重算一次目标 CPSR，
      只在「算出来的值」与「执行器给出的值」不一致时才回写（自校验，不乱改）。
"""

import struct

FIELD_BITS = {0x1: 0x000000FF,   # c
              0x2: 0x0000FF00,   # x
              0x4: 0x00FF0000,   # s
              0x8: 0xFF000000}   # f

WFI = 0xE320F003
WFE = 0xE320F002

# 掩码必须覆盖 bit22（R 位：0=CPSR，1=SPSR）。
# 曾经用 0x0FB0FFF0 —— 它**不检查 bit22**，于是 msr spsr_* 被当成 msr cpsr_*，
# 被本模块"修正"成把 SPSR 的值写进 CPSR，直接把 CPU 的模式改掉。
# 这就是中断返回时 PC 被破坏的真正原因（见 docs/PENTAX-K3II-中断与定时器 第 8 节）。
_MSR_REG_MASK = 0x0FF0FFF0
_MSR_REG_VAL = 0x0120F000     # msr cpsr_<fields>, Rm
_MSR_SPSR_VAL = 0x0160F000    # msr spsr_<fields>, Rm
_MSR_IMM_MASK = 0x0FB0F000
_MSR_IMM_VAL = 0x0320F000


def scan(image: bytes, base: int) -> dict:
    """返回 {地址: (mask, 是否寄存器形式, 寄存器号或立即数)}。"""
    sites = {}
    n = len(image) - 4
    for off in range(0, n, 4):
        w = struct.unpack_from("<I", image, off)[0]
        cond = (w >> 28) & 0xF
        if (w & _MSR_REG_MASK) == _MSR_REG_VAL:
            mask = (w >> 16) & 0xF
            if mask:
                sites[base + off] = (cond, mask, True, w & 0xF, False)
        elif (w & _MSR_REG_MASK) == _MSR_SPSR_VAL:
            mask = (w >> 16) & 0xF
            if mask:
                sites[base + off] = (cond, mask, True, w & 0xF, True)
        elif (w & _MSR_IMM_MASK) == _MSR_IMM_VAL:
            mask = (w >> 16) & 0xF
            if mask:
                sites[base + off] = (cond, mask, False, w & 0xFFF, False)
    return sites


def msr_spsr_needs_fix(image: bytes, base: int) -> int:
    """统计镜像里 msr spsr_<fields> 形式的站点数（诊断用）。"""
    return sum(1 for v in scan(image, base).values() if v[4])


def scan_wait(image: bytes, base: int) -> set:
    """扫出 WFI / WFE 站点。

    实测：固件在 0x022EC460 处有 wfi，历史上被当成「程序结束」——
    其实是**空闲等待中断**。Unicorn 执行 wfi 会直接让 emu_start 返回，
    所以我们必须在钩子里自己接管，否则会误判成「跑完了」。
    """
    out = set()
    n = len(image) - 4
    for off in range(0, n, 4):
        w = struct.unpack_from("<I", image, off)[0]
        if w in (WFI, WFE):
            out.add(base + off)
    return out


def cond_holds(cond: int, cpsr: int) -> bool:
    """ARM 条件码判定（0..14；15 恒成立）。"""
    if cond == 0xE:
        return True
    n = (cpsr >> 31) & 1
    z = (cpsr >> 30) & 1
    c = (cpsr >> 29) & 1
    v = (cpsr >> 28) & 1
    if cond == 0x0: return z == 1
    if cond == 0x1: return z == 0
    if cond == 0x2: return c == 1
    if cond == 0x3: return c == 0
    if cond == 0x4: return n == 1
    if cond == 0x5: return n == 0
    if cond == 0x6: return v == 1
    if cond == 0x7: return v == 0
    if cond == 0x8: return c == 1 and z == 0
    if cond == 0x9: return c == 0 or z == 1
    if cond == 0xA: return n == v
    if cond == 0xB: return n != v
    if cond == 0xC: return z == 0 and n == v
    if cond == 0xD: return z == 1 or n != v
    return False


def apply(old_cpsr: int, mask: int, value: int) -> int:
    """按 ARM 语义算出 MSR 之后应有的 CPSR。"""
    bits = 0
    for k, b in FIELD_BITS.items():
        if mask & k:
            bits |= b
    return (old_cpsr & ~bits & 0xFFFFFFFF) | (value & bits)


def ror(value: int, amount: int) -> int:
    amount &= 31
    if amount == 0:
        return value & 0xFFFFFFFF
    return ((value >> amount) | (value << (32 - amount))) & 0xFFFFFFFF
