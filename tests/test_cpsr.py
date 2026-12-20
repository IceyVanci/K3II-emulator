"""MSR -> CPSR 语义修补的回归。

这一条是整轮推进里最关键的一次修正：
Unicorn 的 Cortex-A9/A8 模型执行 msr cpsr_c, #0x13 时不按 ARM 语义清 F 位，
而 K-3 II 因 MIDR 门禁必须用 A9。后果是 T-Kernel 的内存分配恒返回 E_CTX，
固件拿到 NULL 解引用，掉进降级循环、永久关中断。

所以这里既测「修补算得对」，也测「修补真的生效了」。
"""

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_CPU_ARM_CORTEX_A9

from k3ii.engine import cpsr
from k3ii.engine.cpu import Cpu

MSR_CPSR_C = bytes.fromhex("03f021e3")   # msr cpsr_c, #3   （立即数形式，样本用）
MSR_CPSR_C13 = bytes.fromhex("13f021e3") # msr cpsr_c, #0x13


def test_unicorn_a9_really_has_the_bug():
    """把缺陷本身钉住：哪天 Unicorn 修了这条测试会失败，提醒我们删掉工作区。"""
    m = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    m.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    m.mem_map(0x1000, 0x1000)
    m.mem_write(0x1000, MSR_CPSR_C13)
    m.reg_write(UC_ARM_REG_CPSR, 0x1D3)
    m.emu_start(0x1000, 0, 0, 1)
    after = m.reg_read(UC_ARM_REG_CPSR)
    assert after & 0x40, "Unicorn 的 A9 已经会清 F 了，请删除 engine/cpsr.py 的修补"
    assert not after & 0x80, "I 位是被正常清掉的（只有 F 有问题）"


def test_scan_finds_the_known_site(image):
    sites = cpsr.scan(image, 0x02000000)
    assert sites, "一个 MSR 站点都没扫到，说明扫法错了"
    cond, mask, is_reg, operand, is_spsr = sites[0x02151EE4]
    assert (cond, mask, is_reg, operand) == (0xE, 0x1, True, 3)
    assert is_spsr is False, "0x02151EE4 是 msr cpsr_c，不该被判成 spsr"


def test_spsr_and_cpsr_forms_are_distinguished(image):
    """掩码必须覆盖 bit22。曾经漏掉它，导致 msr spsr_* 被当成 msr cpsr_* 去『修正』，
    直接把 SPSR 的值写进 CPSR、改掉处理器模式——那是中断返回跳飞的真正原因。"""
    sites = cpsr.scan(image, 0x02000000)
    assert sites[0x022EC2D8][4] is True, "0x022EC2D8 是 msr spsr_fsxc，必须判成 spsr"
    spsr_sites = [a for a, v in sites.items() if v[4]]
    assert len(spsr_sites) > 0


def test_apply_matches_arm_semantics():
    # msr cpsr_c, r3 且 r3 = 0x13：I 与 F 都应清 0，模式变 SVC
    assert cpsr.apply(0x1D3, 0x1, 0x13) == 0x113


def test_cond_holds():
    assert cpsr.cond_holds(0xE, 0) is True
    assert cpsr.cond_holds(0x0, 1 << 30) is True     # EQ，Z=1
    assert cpsr.cond_holds(0x0, 0) is False
    assert cpsr.cond_holds(0x1, 0) is True           # NE，Z=0


def test_fix_engages_and_boot_gets_past_the_allocator(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    stats = cpu.run(max_ins=1_100_000)
    assert stats["cpsr_fixes"] > 0, "修补一次都没触发，说明没接上"
    # 修补前 71 万条就 data abort；修补后 110 万条内不应再有 data abort
    assert "dabt" not in stats["exceptions"]["counts"]
    bad = [r for r in cpu.journal.records if r.region == "UNMAPPED"]
    assert bad == []
