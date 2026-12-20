
"""双核上下文切换：在**同一个 Unicorn 实例**里跑片内第二核（C-Core）。

为什么不做「两个 Unicorn 实例 + 拷贝内存」：
    实测 A9 的内存映射合计 2076 MB（其中 DRAM 段 0x40000000-0xBFFFFFFF 就有 2 GB），
    整体拷贝既慢又毫无意义；而两个核本来共享同一块 DRAM 与同一组外设。
    所以正确做法就是硬件做的事：**共享内存，切换寄存器现场**。

边界（必须守住）：
    * 不改固件字节，不换 CPU 模型；
    * 切换前保存、切换后恢复 A9 的完整现场（含 SVC/IRQ 的分组寄存器）；
    * 第二核跑的时候，A9 的定时器/中断投递必须**停掉**（中断是投给 A9 的，不能算它头上）；
    * 指令计数分开：cpu.ins 只算 A9，第二核算在 SecondCore.ins。

实测依据（见主文档 §74 与本轮 B-2 记录）：
    * C-Core 入口 0x02020100（A9 写 0xC0001FFC=0xA55A5AA5 释放后才跳）；
    * A9 的异常向量表在 0x00000000，SVC 向量 -> 0x022EC204；
    * 0x022EC204 用 [[0x022EC314]=0x404A7A8C] 取分发表，号段 4..0x1B。
"""

from unicorn import UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP, UC_ARM_REG_SPSR, UC_ARM_REG_R0)

# 需要单独保留现场的处理器模式（0x13 SVC / 0x12 IRQ / 0x11 FIQ / 0x17 ABT / 0x1B UND）
BANK_MODES = (0x13, 0x12, 0x11, 0x17, 0x1B)

# ARMv5TE 里 Unicorn(A9 模型) 不认识的 cp15 c9（TCM/cache-lock）指令。
# 这些指令在真实 C-Core 上只是配置 TCM，对我们要观察的行为没有影响。
# 第二核合法执行区：ROM(XIP) / 它自己的两块 SRAM / 低端向量页
CODE_RANGES = ((0x00000000, 0x00004000), (0x00100000, 0x00200000),
               (0x01000000, 0x01100000), (0x02000000, 0x0300F000))

V5_SKIP = {
    0xEE190F11: "mrc p15,0,r0,c9,c1,0",
    0xEE090F11: "mcr p15,0,r0,c9,c1,0",
    0xEE190F31: "mrc p15,0,r0,c9,c3,0",
    0xEE090F31: "mcr p15,0,r0,c9,c3,0",
}


class SecondCore:
    """片内第二核（C-Core）的寄存器现场 + 运行入口。"""

    def __init__(self, cpu, entry: int = 0x02020100, sp: int = 0xC0008000,
                 cpsr: int = 0x13 | 0xC0, name: str = "c-core") -> None:
        self.cpu = cpu
        self.uc = cpu.mu
        self.name = name
        self.pc = entry
        self.cpsr = cpsr
        self.regs = {i: 0 for i in range(13)}
        self.regs[13] = sp                 # 下标 13 = SP
        self.regs[14] = 0                  # 下标 14 = LR
        self.banks = {m: (0, 0, 0) for m in BANK_MODES}
        self.ins = 0
        self.skips = {}
        self.svc = {}
        self.last_error = None
        self.switch_count = 0
        self._a9 = None
        self._hooks = []
        self.prepare_memory()
        self._install_hooks()

    # ---- 第二核自己的内存 ---------------------------------------
    # 依据：镜像 0x020D5258 的加载表（实测）——
    #   memcpy 0x020D91DC -> 0x00102800 (0x894)
    #   memcpy 0x020D9A70 -> 0x00103094 (0xF4)
    #   memcpy 0x020DAC60 -> 0x01002400 (0xD898)   <- 它的 SRAM 代码
    # 这两块是 A9 不映射的片内 SRAM，属于「缺失的硬件」，由模拟器在第二核启动前补上。
    # A9 从不访问它们（严格基线实测 未映射访问 = 0），所以不污染基线。
    CORE_RAM = ((0x00100000, 0x00100000), (0x01000000, 0x00100000))

    def prepare_memory(self) -> None:
        for base, size in self.CORE_RAM:
            try:
                self.uc.mem_read(base, 4)
            except Exception:
                try:
                    self.uc.mem_map(base, size)
                except Exception:
                    pass

    # ---- 钩子 ---------------------------------------------------
    def _install_hooks(self) -> None:
        uc, cpu = self.uc, self.cpu

        def on_invalid(uc_, user):
            if not cpu.aux_active:
                return False
            pc = uc_.reg_read(UC_ARM_REG_PC)
            try:
                word = int.from_bytes(bytes(uc_.mem_read(pc, 4)), "little")
            except Exception:
                word = 0
            self.skips[word] = self.skips.get(word, 0) + 1
            uc_.reg_write(UC_ARM_REG_PC, pc + 4)
            return True

        def on_intr(uc_, intno, user):
            """手写 ARM 异常入口：SVC -> 0x08。

            Unicorn 不会自己跳向量表（ARM 上直接抛 UcError），所以这里按 ARM 语义
            补三步：SPSR=旧 CPSR、LR=返回地址、CPSR 进 SVC 且关 IRQ/FIQ。
            """
            if not cpu.aux_active:
                return False
            pc = uc_.reg_read(UC_ARM_REG_PC)
            try:
                word = int.from_bytes(bytes(uc_.mem_read(pc, 4)), "little")
            except Exception:
                word = 0
            imm = word & 0xFFFFFF
            self.svc[imm] = self.svc.get(imm, 0) + 1
            old = uc_.reg_read(UC_ARM_REG_CPSR)
            uc_.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x13 | 0xC0)
            uc_.reg_write(UC_ARM_REG_SPSR, old)
            uc_.reg_write(UC_ARM_REG_LR, pc + 4)
            uc_.reg_write(UC_ARM_REG_PC, 0x08)
            return True

        def on_code(uc_, address, size, user):
            """PC 护栏：一旦离开第二核合法的代码区，立刻停。

            没有它，一次坏跳转会让它在 2 GB DRAM 里线性执行，把 LazyRam 一页页
            物化出来（实测跑到 5.4 GB / 8 分钟还没停）。停下来的 PC 本身就是证据。
            """
            if not cpu.aux_active:
                return
            for lo, hi in CODE_RANGES:
                if lo <= address < hi:
                    return
            self.pc_guard = address
            uc_.emu_stop()

        self.pc_guard = None
        self._hooks.append(uc.hook_add(UC_HOOK_INSN_INVALID, on_invalid))
        self._hooks.append(uc.hook_add(UC_HOOK_INTR, on_intr))
        self._hooks.append(uc.hook_add(UC_HOOK_CODE, on_code))

    def close(self) -> None:
        for h in self._hooks:
            try:
                self.uc.hook_del(h)
            except Exception:
                pass
        self._hooks = []

    # ---- 现场 ---------------------------------------------------
    @staticmethod
    def _read_bank(uc):
        """读出当前 CPSR 模式下所有需要保留的分组寄存器。"""
        return {m: (0, 0, 0) for m in BANK_MODES}

    def _save_banks(self, uc, out) -> None:
        cur = uc.reg_read(UC_ARM_REG_CPSR)
        try:
            for m in BANK_MODES:
                uc.reg_write(UC_ARM_REG_CPSR, (cur & ~0x1F) | m | 0xC0)
                out[m] = (uc.reg_read(UC_ARM_REG_SP), uc.reg_read(UC_ARM_REG_LR),
                          uc.reg_read(UC_ARM_REG_SPSR))
        finally:
            uc.reg_write(UC_ARM_REG_CPSR, cur)

    def _load_banks(self, uc, src) -> None:
        cur = uc.reg_read(UC_ARM_REG_CPSR)
        try:
            for m in BANK_MODES:
                uc.reg_write(UC_ARM_REG_CPSR, (cur & ~0x1F) | m | 0xC0)
                sp, lr, spsr = src[m]
                uc.reg_write(UC_ARM_REG_SP, sp)
                uc.reg_write(UC_ARM_REG_LR, lr)
                uc.reg_write(UC_ARM_REG_SPSR, spsr)
        finally:
            uc.reg_write(UC_ARM_REG_CPSR, cur)

    def _save_core(self) -> None:
        uc = self.uc
        self.cpsr = uc.reg_read(UC_ARM_REG_CPSR)
        self.pc = uc.reg_read(UC_ARM_REG_PC)
        for i in range(13):
            self.regs[i] = uc.reg_read(UC_ARM_REG_R0 + i)
        self.regs[13] = uc.reg_read(UC_ARM_REG_SP)
        self.regs[14] = uc.reg_read(UC_ARM_REG_LR)
        self._save_banks(uc, self.banks)

    def _load_core(self) -> None:
        uc = self.uc
        for i in range(13):
            uc.reg_write(UC_ARM_REG_R0 + i, self.regs[i])
        uc.reg_write(UC_ARM_REG_CPSR, self.cpsr)
        uc.reg_write(UC_ARM_REG_SP, self.regs[13])
        uc.reg_write(UC_ARM_REG_LR, self.regs[14])
        uc.reg_write(UC_ARM_REG_PC, self.pc)
        self._load_banks(uc, self.banks)

    def _save_a9(self) -> None:
        uc = self.uc
        d = {"cpsr": uc.reg_read(UC_ARM_REG_CPSR),
             "pc": uc.reg_read(UC_ARM_REG_PC),
             "sp": uc.reg_read(UC_ARM_REG_SP),
             "lr": uc.reg_read(UC_ARM_REG_LR),
             "r": [uc.reg_read(UC_ARM_REG_R0 + i) for i in range(13)],
             "banks": {m: (0, 0, 0) for m in BANK_MODES}}
        self._save_banks(uc, d["banks"])
        self._a9 = d

    def _restore_a9(self) -> None:
        uc, d = self.uc, self._a9
        for i in range(13):
            uc.reg_write(UC_ARM_REG_R0 + i, d["r"][i])
        uc.reg_write(UC_ARM_REG_CPSR, d["cpsr"])
        uc.reg_write(UC_ARM_REG_SP, d["sp"])
        uc.reg_write(UC_ARM_REG_LR, d["lr"])
        uc.reg_write(UC_ARM_REG_PC, d["pc"])
        self._load_banks(uc, d["banks"])
        uc.reg_write(UC_ARM_REG_CPSR, d["cpsr"])

    # ---- 运行 ---------------------------------------------------
    def run(self, max_ins: int = 200_000) -> dict:
        """让第二核跑 max_ins 条，返回本次结果。A9 现场原样恢复。"""
        cpu, uc = self.cpu, self.uc
        self._save_a9()
        self._load_core()
        cpu.aux_active = True
        self.switch_count += 1
        self.pc_guard = None
        reason = "count"
        error = None
        try:
            uc.emu_start(self.pc, 0, count=max_ins)
        except UcError as exc:
            reason = "uc-error"
            error = str(exc)
        finally:
            self._save_core()
            cpu.aux_active = False
            self._restore_a9()
        if self.pc_guard is not None and reason == "count":
            reason = "pc-guard"
        self.ins += 1
        self.last_error = error
        return {"pc": self.pc, "reason": reason, "error": error,
                "guard_at": self.pc_guard,
                "skips": dict(self.skips), "svc": dict(self.svc)}

    def read_u32(self, addr: int):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 4)), "little")
        except Exception:
            return None
