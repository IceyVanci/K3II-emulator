"""ARMv7-A 异常进入（P4 第一块）。

实测依据（全部来自 k3ii 镜像本身，可复现）：

1. 镜像首 0x40 字节就是向量表，并且用的是 LDR-PC 形式而不是 B：
       0x02000000  E59FF018  ldr pc,[0x02000020]
       0x02000004  E59FF018  ldr pc,[0x02000024]
       0x02000008  E59FF018  ldr pc,[0x02000028]   <- SVC
       0x0200000C  E59FF018  ldr pc,[0x0200002C]
       0x02000010  E59FF018  ldr pc,[0x02000030]
       0x02000014  E320F000  nop                (reserved)
       0x02000018  EA000009  b   0x02000044       <- IRQ
       0x0200001C  E59FF018  ldr pc,[0x0200003C]
   字面量池 0x02000020.. = 02000200 / 022EC154 / 022EC204 / 022EC27C / 022EC28C / 022EC2C0

2. SVC 入口桩 0x022EC204 的语义把硬件契约写死在这里：
       022EC204  push {r3, ip, lr}      <- 要求 LR_svc = svc 指令的下一条
       022EC208  mrs  ip, spsr          <- 要求 SPSR_svc = 调用者 CPSR
       022EC21C  ldreq ip,[lr,#-4]      <- 从 [lr-4] 读回 svc 指令，取 imm24
       ...
       022EC2D0  ldm sp!,{r3} / ldm sp!,{ip} / msr spsr_fsxc,ip / ldm sp!,{r3,ip,pc}^
   所以「进入时 LR/SPSR 是谁」不是猜测，是桩代码直接读的。

3. SCTLR.V 从未被置 1：复位路径 0x0200023C 改的是 **辅助控制寄存器**
   (MCR p15,0,r0,c1,c0,2)，不是 SCTLR。全镜像只有一处 VBAR 写入
   (0x020B4D50, MCR p15,0,r0,c12,c0,0)，后面紧跟一个 b . 自旋，是 panic 挂死路径。
   => 向量基址是 0x00000000（低向量）。

4. 于是这里有一个必须显式承认的模型假设：
   **H-VEC-ALIAS：启动器件同时镜像在 0x00000000**。
   证据是「向量表内容只有被镜像到 0 才可能生效」——表里的字面量指向
   0x02000200 / 0x022ECxxx，正是本镜像里的地址。表现为：本模块把镜像首页
   映射到 0x00000000，让 LDR-PC 用**真实指令语义**完成跳转，而不是在代码里
   硬编码 handler 地址。若固件写这片区域，会记账为 boot-mirror-write。

未验证项：IRQ/FIQ 的 LR 回退量只按 ARM ARM 定义实现，尚未被固件实测确认。

【实测·2026-11-28】中断号 → 设备的映射（靠「记录里出现哪个外设地址」定位）：

    irq 0..7   USIO 四通道，寄存器基 0x30080020 / 0x30080030 / 0x30080040 / 0x30080050
    irq 10/11  blk200x 一族（0x20000000）

**教训**：曾经一直用 5 号做注入实验，而 5 号是 USIO 通道 2 的接收/错误侧。
等于反复告诉串口驱动「有数据来了」而实际没有 —— 固件因此走错误处理路径、
关掉中断、再也不醒。注入中断必须连事件一起伪造才算数，只投中断号是造假。
"""

import collections

from unicorn import UC_HOOK_INTR
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SPSR)

# Unicorn / QEMU ARM 异常号
EXCP_UDEF, EXCP_SWI, EXCP_PABT, EXCP_DABT, EXCP_IRQ, EXCP_FIQ = 1, 2, 3, 4, 5, 6

# 向量表偏移（低向量基址 + off）
VEC_UNDEF, VEC_SWI, VEC_PABT, VEC_DABT, VEC_IRQ, VEC_FIQ = 0x04, 0x08, 0x0C, 0x10, 0x18, 0x1C

MODE_SVC = 0x13
MODE_IRQ = 0x12
MODE_FIQ = 0x11

PSR_I, PSR_A, PSR_T = 0x80, 0x100, 0x20

KIND = {EXCP_UDEF: "undef", EXCP_SWI: "svc", EXCP_PABT: "pabt",
        EXCP_DABT: "dabt", EXCP_IRQ: "irq", EXCP_FIQ: "fiq"}

_MODE_OF = {"undef": MODE_SVC, "svc": MODE_SVC, "pabt": MODE_SVC, "dabt": MODE_SVC,
            "irq": MODE_IRQ, "fiq": MODE_FIQ}

_VEC_OF = {"undef": VEC_UNDEF, "svc": VEC_SWI, "pabt": VEC_PABT,
           "dabt": VEC_DABT, "irq": VEC_IRQ, "fiq": VEC_FIQ}


class ExceptionUnit:
    """把 Unicorn 的 UC_HOOK_INTR 翻译成真实 ARMv7-A 异常进入。"""

    def __init__(self, uc, journal=None, image: bytes = b"", image_base: int = 0x02000000,
                 mirror_page: bool = True) -> None:
        self.uc = uc
        self.journal = journal
        self.image = image
        self.image_base = image_base
        self.vector_base = 0x00000000
        # 低内存窗口大小。实测证据（2026-11-30，_analysis/bx8_lowmem.py）：
        # LVS 绑定函数 0x02662C04 会从 0x00000FC8 起清一张半字表
        # （pc=0x027B263C 的 strh r1,[r2,#0x38] 落到 0x00001000），
        # 说明固件把 0x0000_1000 之后也当作可写 RAM，而不是只有 1 页向量表。
        # 只映射 0x1000 时该写会被 strict 判为未建模访问而中断绑定流程。
        self.low_ram_size = 0x4000
        self.mirrored = mirror_page
        self.counts = collections.Counter()
        self.svc_numbers = collections.Counter()
        self.trace = []            # 最近的 (kind, number, lr, spsr, pc)
        self.unhandled = []
        self.total = 0
        self.limit = 0             # >0 时到达上限就停（诊断用，防止异常风暴拖死进程）
        self.vector_forms = {}     # kind -> (解析方式, 目标)
        self._last_irq = -1

    # ---- 装配 -------------------------------------------------------
    def install(self) -> None:
        if self.mirrored:
            self.uc.mem_map(self.vector_base, self.low_ram_size)
            # mem_map 出来就是零填，所以 0x1000 之后天然是 RAM；
            # 只有前 4 KiB 需要把镜像里的向量表搬过去。
            self.uc.mem_write(self.vector_base, bytes(self.image[:0x1000]))
        self.uc.hook_add(UC_HOOK_INTR, self._on_intr)

    # ---- 异常号提取 -------------------------------------------------
    def _svc_number(self, lr: int) -> int:
        try:
            if self.uc.reg_read(UC_ARM_REG_CPSR) & PSR_T:
                raw = self.uc.mem_read(lr - 2, 2)
                return int.from_bytes(bytes(raw), "little") & 0xFF
            raw = self.uc.mem_read(lr - 4, 4)
            return int.from_bytes(bytes(raw), "little") & 0x00FFFFFF
        except Exception:
            return -1

    # ---- 向量解析 ---------------------------------------------------
    # 为什么不在 0x00000000 上直接执行向量表：
    #   实测（probe_zero*.py）Unicorn 2.1.4 在异常钩子里把 PC 指向 0x00000000 页后，
    #   取指会失败并升级成 prefetch abort（同样的字节在 0x02000008 上执行正常）。
    #   这是执行器的缺陷，不是固件的语义。向量表项本身只是 LDR-PC / B 的纯 PC 计算，
    #   所以在这里按真实指令语义解析出目标并直接跳转，语义等价且不依赖该缺陷。
    def _read_u32(self, addr: int) -> int:
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 4)), "little")
        except Exception:
            off = addr - self.image_base
            if 0 <= off <= len(self.image) - 4:
                return int.from_bytes(self.image[off:off + 4], "little")
            return 0

    def resolve_vector(self, off: int) -> tuple:
        """返回 (target, how)。只认目标固件实际使用的两种形式。"""
        ins = self._read_u32(self.image_base + off)
        # ldr pc, [pc, #imm]   (cond=1110, bits27..16 = 0x59F)
        if (ins & 0xFFFFF000) == 0xE59FF000:
            imm = ins & 0xFFF
            lit = self._read_u32(self.image_base + off + 8 + imm)
            return lit, "ldr-pc"
        # b <offset>  (cond=1110, bits27..24 = 0xA)
        if (ins >> 24) == 0xEA:
            d = ins & 0xFFFFFF
            if d & 0x800000:
                d -= 0x1000000
            return (self.image_base + off + 8 + d * 4) & 0xFFFFFFFF, "b"
        return 0, "unknown(0x%08X)" % ins

    # ---- 进入 -------------------------------------------------------
    def _on_intr(self, uc, intno, user) -> None:
        kind = KIND.get(intno)
        if kind is None:
            self.unhandled.append(intno)
            return
        self.enter(kind)

    def enter_irq(self, number: int, pc: int = None) -> bool:
        """由模型侧主动发起的 IRQ（定时器/中断注入）。

        只有在 CPSR.I 清零时才真正进入，这样固件用 cpsid/cpsie 关中断的行为
        会被如实尊重 —— 否则注入会打断临界区，制造出真机上不可能出现的状态。
        """
        cpsr = self.uc.reg_read(UC_ARM_REG_CPSR)
        if cpsr & PSR_I:
            return False
        if pc is None:
            pc = self.uc.reg_read(UC_ARM_REG_PC)
        self._last_irq = number
        self.enter("irq")
        return True

    def enter(self, kind: str) -> None:
        uc = self.uc
        cpsr = uc.reg_read(UC_ARM_REG_CPSR)
        pc = uc.reg_read(UC_ARM_REG_PC)

        if kind == "svc":
            lr = pc                      # Unicorn 报的就是 svc 的下一条
        elif kind in ("irq", "fiq", "pabt"):
            lr = pc + 4
        else:                            # undef / dabt
            lr = pc

        new = (cpsr & ~0x1F) | _MODE_OF[kind]
        new |= PSR_I | PSR_A             # T 位保持不变（interworking）

        uc.reg_write(UC_ARM_REG_CPSR, new)
        uc.reg_write(UC_ARM_REG_SPSR, cpsr)
        uc.reg_write(UC_ARM_REG_LR, lr)

        number = -1
        if kind == "svc":
            number = self._svc_number(lr)
            self.svc_numbers[number] += 1
        self.counts[kind] += 1
        if len(self.trace) < 4096:
            self.trace.append((kind, number, lr, cpsr, pc))

        if self.journal is not None:
            self.journal.add(ins=0, pc=pc, kind="EXCEPTION", addr=lr, size=4,
                             value=number & 0xFFFFFFFF, region=kind,
                             reason="vector-entry")

        target, how = self.resolve_vector(_VEC_OF[kind])
        if kind not in self.vector_forms:
            self.vector_forms[kind] = (how, target)
        if target == 0:
            target = self.vector_base + _VEC_OF[kind]
        uc.reg_write(UC_ARM_REG_PC, target)

        self.total += 1
        if self.limit and self.total >= self.limit:
            uc.emu_stop()

    # ---- 报告 -------------------------------------------------------
    def summary(self) -> dict:
        return {
            "counts": dict(self.counts),
            "svc_numbers": {("%d" % k if k >= 0 else "?"): v
                            for k, v in sorted(self.svc_numbers.items())},
            "unhandled": self.unhandled[:16],
            "vectors": {k: {"how": v[0], "target": "0x%08X" % v[1]}
                        for k, v in self.vector_forms.items()},
            "first_trace": [{"kind": k, "n": n, "lr": "0x%08X" % lr,
                             "cpsr": "0x%08X" % c, "pc": "0x%08X" % p}
                            for k, n, lr, c, p in self.trace[:16]],
        }
