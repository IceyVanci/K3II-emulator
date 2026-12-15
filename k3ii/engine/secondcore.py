
"""第二核（C-Core）的独立实例执行器 —— 可复用的那一份。

【2026-12-13 重要更新：入口别再用 0x02020100】
    正确走法是**从复位向量 0x02000200 起跑**，让固件自己判身份：
        0x02000200  -> 写 0xC0001FFC = 0xFFFFFFFF -> 读 MIDR -> 与 part 0xC090（Cortex-A9）比较
        不相等（"我不是 A9"）-> 0x02000420 自旋等 0xC0001FFC == 0xA55A5AA5（交班字）
        -> 0x02000434 ldr r0,=0x02020100 ; bx r0 -> 第二核主体
    实测（_analysis/m24_core1boot_report.md）：Unicorn 默认核的 MIDR = 0x412FC0F1（part 0xC0F），
    **天然不命中 0xC090，不需要任何 MIDR 改写**；入口换成 0x02000200 后能跑满 600,000 条、
    零 uc-error、717 次 SVC，走到 0x020214FC。旧文件里"入口 0x02020100"是从错的地方起跑。
    注意：这条协议**不能**在同一实例里跑（cpu.py 把宿主钉成 CORTEX_A9，MIDR 恰好是 0xC090）。

    交班字的处理要按硬件语义：第二核复位第一条指令会把 0xC0001FFC 写成 0xFFFFFFFF，
    所以要等它自旋到第 2 圈再把 A9 写下的 0xA55A5AA5 投进去（共享 SRAM 的跨核可见性）。

    第二核随后会跑 C 启动的**初始化表**（0x020D524C，10 项 × 16 字节：src,dst,len,copy_fn），
    把 ROM 内容装进低 ITCM(0x0)、ITCM(0x00102800/0x00103094/0x00103188)、
    代码 SRAM(0x01002400, 0xD898 B) 与 DRAM —— 实测这 10 项**全部跑通**（写入次数与表长度逐项吻合）。
    已知缺口：ITCM 开头 0x00100000–0x001027FF 这 10 KB **没有任何表项覆盖**，而镜像里有
    234 个字面量指向该区间（0x00100000×67、0x00100001×65）⇒ 一旦调用到那里就执行零字节。
    这是当前唯一还开着的口子，详见 _analysis/m24_core1_report.md 与 m24_itcm_entry.py。

为什么是「独立实例」而不是「同一实例切寄存器」
    实测：同一 Unicorn 实例里切寄存器跑 C-Core，第 1 轮就失控（常驻内存 5 GB、十分钟不返回，
    见 _analysis/b2_dual.py 与主文档 §76.2）。所以这里退回**独立实例 + 从宿主核拷贝内存**。
    代价要记住：外设是零页、写回不同步回 A9。这是**探路级**保真度，不是最终架构。

为什么内存在 40 个区里挑
    照抄宿主核的 mem_regions（去掉 2 GB DRAM 段，只取固件实际用的前 12 MB），
    再把外设区一律零页预映射。这样 unmapped 只会发生几十页；
    否则每个外设访问都要 try 一次 mem_map，速度会掉到 400 微秒/条。

为什么 SVC 要「直投」
    C-Core 有**自己的**向量表（它启动早期自己写到 0x00000000）和**自己的 SVC 号段**：
        0..5   -> 0x020B4EC4（共享库里的分派器，自己读 [lr-4] 取号）
        6..0x10 -> ITCM 里 0x37AC 处的跳转表
    而 A9 的号段 4..0x1B 里 0..3 是「致命错误转储」，拿 A9 的表跑 C-Core 必然死循环。
    unicorn 的 UC_HOOK_INTR 在本环境改不了 PC 到向量，所以直接跳到分派器（见主文档 §78）。

实测能到什么程度（2026-12-04）
    22 万条：硬件资源登记表 0x40006944 有 264 项
    41 万条：CMatrixSwitchService / CSwitchService 构造完成
    之后：用它自己的对象调 0x0209C720(obj,3)，S1 电平能正确翻转 status[5].bit4
"""

from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UcError)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_SPSR)

# ---- 实测常量 ----
ENTRY = 0x02020100          # A9 写 0xC0001FFC=0xA55A5AA5 之后跳到这里
SP_INIT = 0xC0008000
SVC_DISPATCH = 0x020B4EC4   # SVC 0..5 的分派器
SVC_VECTOR = 0x00000008     # C-Core 自己的 SVC 向量（它启动早期写入 0xE59FF018 = ldr pc,[pc,#0x18]）
# A9 分派器 0x020B4EC4 使用的分发表（实测自镜像 0x020B4EDC）：SVC 0..5 的处理器
SVC_TABLE = (0x020B4FC0, 0x020B4F78, 0x020B516C, 0x020B4EF4, 0x020B4F04, 0x020B4F14)
# 按异常类型投递的目标（C-Core 自己写的向量表，实测：0x04->0x3758, 0x08->0x377C(svc), 0x0C->0x3764,
# 0x10->0x3770, 0x18->0x3640, 0x1C->0x3754）。
# **键是 Unicorn/QEMU 的 exception_index（EXCP_*），不是 ARM 异常向量号**（E55-6 更正，2026-12-16）：
#   1=EXCP_UDEF, 2=EXCP_SWI, 3=EXCP_PREFETCH_ABORT, 4=EXCP_DATA_ABORT, 5=EXCP_IRQ,
#   6=EXCP_FIQ, 7=EXCP_BKPT, 13=EXCP_SMC。本环境装了 UC_HOOK_INSN_INVALID：1=UDEF 走 INVALID 钩子、不经 INTR。
# 结构：exception_index -> (名字, 目标模式, 目标地址, LR 增量, 入口 CPSR 掩码)
#   LR 增量按实测：SVC 触发时 PC 已越过指令（增量 0）；其余按 ARM 惯例 +4 / +8。
#   掩码对照 QEMU v8.2.0 helper.c:10831–10893：UDEF/SVC → I(0x80)；PABT/DABT → A|I(0x180)；
#   IRQ → A|I(0x180)；FIQ → A|I|F(0x1C0)；BKPT 走 PREFETCH_ABORT 路径（QEMU fall-through）。
EXC_TABLE = {
    1: ("undef", 0x1B, 0x00003758, 4, 0x80),
    2: ("svc", 0x13, SVC_DISPATCH, 0, 0x80),
    3: ("pabt", 0x17, 0x00003764, 4, 0x180),
    4: ("dabt", 0x17, 0x00003770, 8, 0x180),
    5: ("irq", 0x12, 0x00003640, 4, 0x180),
    6: ("fiq", 0x11, 0x00003754, 4, 0x1C0),
    7: ("bkpt", 0x17, 0x00003764, 4, 0x180),
}


def entry_cpsr(old, mode, mask):
    """异常入口后的 CPSR：清模式位 → 置目标模式 → OR 入口掩码（其它位含旧 F 原样保留）。

    QEMU v8.2.0 take_aarch32_exception：spsr=cpsr_read; cpsr=(cpsr & ~M) | mode; daif |= mask。
    E55-5 更正：早先 SVC/exc 入口都写 |0xC0（I+F），把 F 多置 1、A 漏置。
    SVC → mask 0x80；pabt/dabt → 0x180；IRQ → 0x180；FIQ → 0x1C0；UDEF/BKPT → 0x80 / pabt 路径。
    """
    return ((old & ~0x1F) | (mode & 0x1F) | mask) & 0xFFFFFFFF
ITCM_SVC_TABLE = 0x037AC    # SVC 6..0x10 的跳转表（运行期由 C-Core 自己写在 ITCM）
ROM = (0x02000000, 0x0300F000)
DRAM = (0x40000000, 0x40C00000)
# 合法执行区：低端 ITCM / 它自己的两块 SRAM / ROM / DRAM 窗口 / 核间共享
CODE_RANGES = ((0x00000000, 0x00010000), (0x00100000, 0x00200000),
               (0x01000000, 0x01100000), (0x02000000, 0x0300F000),
               (0x40000000, 0x40C00000), (0xC0000000, 0xC0010000))


class SecondCore:
    """在一个独立 Unicorn 实例里跑 C-Core。"""

    def __init__(self, host_cpu, entry: int = ENTRY, sp: int = SP_INIT,
                 svc_entry: str = "lr_pc") -> None:
        """svc_entry="direct"（默认，历史行为）：直接把 PC 设到分派器。

        svc_entry="vector"：把 PC 设到 C-Core 自己的 SVC 向量（0x08）。
        【2026-12-14 E50 警告】vector 模式的 LR 是 pc+4（此时 pc 已越过 SVC 指令），
        比真机多 4 —— 固件读 [lr-4] 会拿到 SVC **后面**那条指令，分派出错。要实验固件向量路径，
        请用「svc_entry="lr_pc" + 自己在 UC_HOOK_INTR 里把 PC 改到 0x08」的写法（_analysis/m33b）。
        另外实测：清 XN 后向量路径能进 0x377C，但 SVC 6..0x10 的 cache 维护会卡在 0x381C 的等待循环
        （Unicorn 的 mrc p15,0,r0,c7,c10,3 不置完成位）—— 详见 _analysis/m33_report.md。
        让**固件自己的入口代码**去建异常帧。

        为什么加这个开关（2026-12-05 实测）：跑飞点 0x020B5158 的 `subs pc,lr,#4`
        所 pop 的 lr 来自 0x020B5134 的 `pop {...}`，而它读的栈是一份「从未被建立过」的帧。
        直投模式跳过了向量入口，向量入口正是负责建帧的代码；
        于是返回路径读到普通局部数据（含上下文指针 0x40008120），跳进 DRAM。
        用 "vector" 可验证这个判断。默认值保持 "direct"，基线不变。
        """
        import unicorn
        self.uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        self.entry = entry
        self.sp = sp
        self.svc_entry = svc_entry
        self.pc = entry
        self.ins = 0
        self.svc = {}
        self.skips = 0
        self.unmapped_pages = []
        self.pc_guard = None
        self._guard_limit = 20000
        self._map_from_host(host_cpu)
        self._install_hooks()

    # ---- 内存 ---------------------------------------------------
    def _map_from_host(self, host) -> None:
        uc = self.uc
        for b, e, _p in host.mu.mem_regions():
            lo, hi = b, e + 1
            if lo < ROM[1] and ROM[0] < hi:            # 镜像段
                lo, hi = max(lo, ROM[0]), min(hi, ROM[1])
            elif DRAM[0] <= lo < DRAM[1]:              # 宿主 DRAM 只搬前 12 MB
                hi = min(hi, DRAM[1])
            # 关键顺序：**先裁剪、后判大小**。
            # 原先是「size > 32 MB 就整段跳过」写在裁剪之前，于是宿主那条 2 GB 的
            # DRAM 段被整个跳过，第二核的 DRAM 根本没映射。后果实测有两层：
            #   1) 一访问 0x40000000 就抛 UcError（E-9 的 A9 跑到 3.5M 条就被打断）；
            #   2) 更隐蔽的一层：on_unmapped 会按需补零页，于是第二核把 0x00000000
            #      当成指令 a1 e0 00 00（andeq r0,r0,r0）一路执行下去，
            #      在观测上表现为「PC 在 DRAM 里线性推进 = 跑飞」，其实是零页。
            if hi - lo > 0x2000000:                    # 仍然不整块搬超大段
                continue
            if hi <= 0x10000:             # 低端留给 C-Core 自己装向量表
                continue
            try:
                uc.mem_map(lo, hi - lo)
            except Exception:
                continue
            try:
                uc.mem_write(lo, bytes(host.mu.mem_read(lo, hi - lo)))
            except Exception:
                pass
        for base, size in ((0x00000000, 0x00010000),      # C-Core 私有 ITCM
                           (0x00100000, 0x00100000),      # 它的 SRAM（数据）
                           (0x01000000, 0x00100000),      # 它的 SRAM（代码，自己 memcpy 进来）
                           (0x0D000000, 0x00010000),      # 探针返回点
                           (0x30080000, 0x00001000),      # USIO（开关矩阵串行通道）
                           (0xD0000000, 0x00010000)):     # GPIO
            try:
                uc.mem_map(base, size)
            except Exception:
                pass

    # ---- 钩子 ---------------------------------------------------
    def _install_hooks(self) -> None:
        uc = self.uc

        def on_invalid(u, user):
            self.skips += 1
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_PC) + 4)
            return True

        def on_unmapped(u, access, address, size, value, user):
            page = address & ~0xFFF
            if len(self.unmapped_pages) > self._guard_limit:
                return False
            if page in self.unmapped_pages:
                return False
            try:
                u.mem_map(page, 0x1000)
            except Exception:
                self.unmapped_pages.append(page)
                return False
            self.unmapped_pages.append(page)
            return True

        def on_intr(u, intno, user):
            self.svc[intno] = self.svc.get(intno, 0) + 1
            pc = u.reg_read(UC_ARM_REG_PC)
            # 【诊断】记录第一次 PrefetchAbort（intno=3）时的 PC —— 它标出 C-Core
            # 第一次执行到“不是有效代码”的地方，是查“代码流为何跑偏”的锚点。
            if intno != 2 and len(getattr(self, "intr_log", [])) < 12:
                if not hasattr(self, "intr_log"):
                    self.intr_log = []
                self.intr_log.append((intno, pc & 0xFFFFFFFF, getattr(self, "last_pc", None)))
            if intno != 2 and not getattr(self, "_unknown_intr_stop", False):
                # 【2026-12-05】只有 intno==2 被证实是 SVC（见 _analysis/m3_a1_calib.py
                # 与 m3_a4_intr.py：bkpt=7、smc=13，udf 与未映射访问都不走 intno）。
                # 其它 intno 属于 unicorn 内部事件；如果像以前那样不处理它会**原地重试**
                # （实测 pc 以 +4 递增、但代码钩子一条都不再触发，形成空转）。
                # 所以这里主动停下来，把现场留给上层诊断，而不是让模拟器空转。
                self._unknown_intr_stop = intno
                self.unknown_intr = (intno, pc & 0xFFFFFFFF, getattr(self, "last_pc", None),
                                     u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                                     u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF)
                u.emu_stop()
                return True
            if intno == 3 and getattr(self, "first_fault", None) is None:
                try:
                    _mem = bytes(u.mem_read((pc & 0xFFFFFFFF), 4))
                except Exception:
                    _mem = None
                self.first_fault = (pc & 0xFFFFFFFF, getattr(self, "last_pc", None),
                                    self.ins, _mem)
            # 【E55-6 更正 · 2026-12-16】unicorn 的 intno 是 QEMU 的 exception_index（EXCP_*），
            # **不是 ARM 异常向量号**（早先 12-05 的「ARM 异常向量号」说法有误，当时 6/7 也未验证）：
            #   1=EXCP_UDEF（本环境走 UC_HOOK_INSN_INVALID，不经 INTR）、2=EXCP_SWI、3=EXCP_PREFETCH_ABORT、
            #   4=EXCP_DATA_ABORT、5=EXCP_IRQ、6=EXCP_FIQ、7=EXCP_BKPT、13=EXCP_SMC。
            # 实测：svc=2、bkpt=7、smc=13（m3 校准 + m42 Part C）；当前只用 2（SVC）与 3（pabt）。
            # svc_entry="exc" 按异常类型分别投到 C-Core 自己的向量目标（表在 0x20..0x38，实测）。
            if self.svc_entry == "exc":
                ent = EXC_TABLE.get(intno)
                if ent:
                    _name, mode, tgt, lr_delta, mask = ent
                    old = u.reg_read(UC_ARM_REG_CPSR)
                    try:
                        u.reg_write(UC_ARM_REG_CPSR, entry_cpsr(old, mode, mask))
                        u.reg_write(UC_ARM_REG_SPSR, old)
                    except Exception:
                        pass
                    u.reg_write(UC_ARM_REG_LR, (pc + lr_delta) & 0xFFFFFFFF)
                    u.reg_write(UC_ARM_REG_PC, tgt)
                    return True
            target = None
            # 【E55-6 更正】实际路径里只有 SVC 走 intno=2（校准：svc #0 / #5 都是 2）；
            # udf 与「跳到未映射」走 UC_ERR_INSN_INVALID / UC_ERR_FETCH_UNMAPPED，不走 intno。
            # 校准实测 bkpt=7、smc=13 也会进 INTR（m42 Part C）——它们**不是** SVC，不要当 SVC 处理。
            # 因此这里**只把 intno==2 当 SVC**；其它值不再投到 SVC 分派器
            # （之前 `0<=intno<=5` 的做法会把别的内部事件当 SVC，实测导致
            #  “分派器 -> 0x3C -> intno=3 -> 分派器” 的自维持死循环）。
            if intno == 2:
                target = SVC_DISPATCH
            elif 6 <= intno <= 0x10:
                try:
                    target = int.from_bytes(bytes(u.mem_read(
                        ITCM_SVC_TABLE + (intno - 6) * 4, 4)), "little")
                except Exception:
                    target = None
            if target and self.svc_entry == "direct_table" and 0 <= intno <= 5:
                # 【2026-12-05】最稳的做法：**直接用 Unicorn 给的 SVC 号**查表，
                # 不让分派器去读 [lr-4]（那里是否真的指向 SVC 指令取决于模型细节）。
                # 表内容来自镜像 0x020B4EDC（实测：0x020B4FC0/4F78/516C/4EF4/4F04/4F14）。
                target = SVC_TABLE[intno]
            if target:
                if self.svc_entry == "vector":
                    target = SVC_VECTOR
                if self.svc_entry == "frame":
                    # 复刻被跳过的向量入口前奏：C-Core 的 0x0000377C 头两条就是
                    #   push {r0, r1}
                    # 我们直投分派器时漏了这一步，于是 SVC 栈比真实流程高 8 字节，
                    # 后续返回路径按帧 pop 时整体错位（实测症状：pop 出 0x40008120）。
                    try:
                        sp = (u.reg_read(UC_ARM_REG_SP) - 8) & 0xFFFFFFFF
                        r0 = u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF
                        r1 = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
                        u.mem_write(sp, r0.to_bytes(4, "little"))
                        u.mem_write(sp + 4, r1.to_bytes(4, "little"))
                        u.reg_write(UC_ARM_REG_SP, sp)
                    except Exception:
                        # 栈页未映射时不强求；保持与 direct 一致
                        pass
                old = u.reg_read(UC_ARM_REG_CPSR)
                u.reg_write(UC_ARM_REG_CPSR, entry_cpsr(old, 0x13, 0x80))   # E55-5：SVC 入口只置 I（不动 F）
                try:
                    u.reg_write(UC_ARM_REG_SPSR, old)
                except Exception:
                    pass
                # 【2026-12-05 实测】UC_HOOK_INTR 触发时 PC 已经**越过** SVC 指令，
                # 所以真实硬件的 lr_svc（= SVC 指令地址 + 4）在这里应当写成 pc，
                # 而不是 pc + 4。写成 pc + 4 会让分派器读 [lr-4] 时
                # 读到 SVC **后面那条**指令的字，掩码后得到 0xA0F00E 这种荒谬“号”，
                # 于是 cmp r2,#5 不成立 -> 直接 movs pc,lr 返回（SVC 变成空操作）。
                # svc_entry='lr_pc' 用来验证这一点；默认仍保持历史行为 'direct'。
                lr_val = pc + 4
                if self.svc_entry in ("lr_pc", "direct_table"):
                    lr_val = pc
                elif self.svc_entry == "auto":
                    # 直接在当前 PC 附近**认出 SVC 指令本身**，据此给出 lr_svc。
                    # 依据：ARM 的 `svc #imm` 编码是 0xEF000000 | imm（ARM）/ 0xDF00|imm（Thumb）。
                    # 分派器第一条就是 ldr r2,[lr,#-4]，必须让它读到 SVC 指令字。
                    lr_val = None
                    for cand, delta in ((pc - 4, 0), (pc, 4)):
                        try:
                            w = int.from_bytes(bytes(u.mem_read(cand & 0xFFFFFFFF, 4)), "little")
                        except Exception:
                            continue
                        if (w & 0xFF000000) == 0xEF000000:
                            lr_val = cand + 4
                            break
                    if lr_val is None:
                        lr_val = pc
                u.reg_write(UC_ARM_REG_LR, lr_val)
                u.reg_write(UC_ARM_REG_PC, target)
                return True
            # 号段外：当作已由另一个核代做，返回 0 继续（探路语义）
            u.reg_write(UC_ARM_REG_R0, 0)
            u.reg_write(UC_ARM_REG_PC, pc + 4)
            return True

        def on_code(u, address, size, user):
            # 记录最后一条已取指地址：诊断异常时用（异常回调里的 PC 未必是故障地址）
            self.last_pc = address
            for lo, hi in CODE_RANGES:
                if lo <= address < hi:
                    return
            self.pc_guard = address
            u.emu_stop()

        uc.hook_add(UC_HOOK_INSN_INVALID, on_invalid)
        uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
        uc.hook_add(UC_HOOK_INTR, on_intr)
        uc.hook_add(UC_HOOK_CODE, on_code)

    # ---- 运行 ---------------------------------------------------
    def reset(self) -> None:
        self.uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
        self.uc.reg_write(UC_ARM_REG_SP, self.sp)
        self.pc = self.entry

    def run(self, max_ins: int = 10_000, timeout_s: float = 20.0) -> dict:
        self.pc_guard = None
        reason = "count"
        try:
            self.uc.emu_start(self.pc, 0, timeout=int(timeout_s * 1e6), count=max_ins)
            self.ins += max_ins
        except UcError as exc:
            reason = str(exc)[:48]
        self.pc = self.uc.reg_read(UC_ARM_REG_PC)
        if self.pc_guard is not None and reason == "count":
            reason = "pc-guard"
        return {"pc": self.pc, "reason": reason, "guard": self.pc_guard,
                "svc": dict(self.svc), "skips": self.skips}

    SPIN = 0x0D000FF0

    def call(self, fn: int, args=(), limit: int = 400_000, timeout_s: float = 20.0) -> bool:
        """在 C-Core 里调一个函数，返回是否走到返回点。"""
        uc = self.uc
        uc.mem_write(self.SPIN, (0xEAFFFFFE).to_bytes(4, "little"))
        done = {"ok": False}

        def h(u, address, size, user):
            if address == self.SPIN:
                done["ok"] = True
                u.emu_stop()

        hh = uc.hook_add(UC_HOOK_CODE, h)
        lr0, sp0, cpsr0 = (uc.reg_read(UC_ARM_REG_LR), uc.reg_read(UC_ARM_REG_SP),
                           uc.reg_read(UC_ARM_REG_CPSR))
        uc.reg_write(UC_ARM_REG_LR, self.SPIN)
        uc.reg_write(UC_ARM_REG_SP, self.sp)
        uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
        for i, a in enumerate(args[:4]):
            uc.reg_write(UC_ARM_REG_R0 + i, a)
        try:
            uc.emu_start(fn, 0, timeout=int(timeout_s * 1e6), count=limit)
        except UcError:
            pass
        uc.hook_del(hh)
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
        uc.reg_write(UC_ARM_REG_SP, sp0)
        uc.reg_write(UC_ARM_REG_LR, lr0)
        return done["ok"]

    # ---- 开关矩阵应答器（缺失硬件） -------------------------------
    # 【实测】矩阵不是 GPIO 直读，而是挂在 USIO 通道 1 上的一串串行读写：
    #   控制 P+0x1C = 0x30080011 / 状态 P+0x24 = 0x30080013 / 数据 P+0x2C = 0x30080014
    # 固件流程：写命令到 0x30080014 -> 等 0x30080013 变成**非 0** -> 读 0x30080014。
    # 外部那颗矩阵芯片镜像里没有，所以在这里补一个应答器（属于「补缺失硬件」）。
    USIO_CTRL = 0x30080011
    USIO_STATUS = 0x30080013
    USIO_DATA = 0x30080014
    MATRIX_SELECT = 0xD0002004   # bit3/4/5 = 三组选通，低有效

    def attach_switch_matrix(self, groups=(0x00, 0x00, 0x00)) -> None:
        """挂上矩阵应答器：读出的是「当前选中组」的位图。"""
        uc = self.uc
        self.matrix_groups = list(groups)
        self.matrix_fixes = 0
        self._matrix_pending = False
        self._matrix_events = []

        def on_write(u, access, address, size, value, user):
            if address == self.USIO_DATA:
                self._matrix_pending = True

        def on_code(u, address, size, user):
            if not self._matrix_pending:
                return
            self._matrix_pending = False
            v = int.from_bytes(bytes(u.mem_read(self.MATRIX_SELECT, 4)), "little")
            if not (v & 0x08):
                sel = 0
            elif not (v & 0x10):
                sel = 1
            elif not (v & 0x20):
                sel = 2
            else:
                sel = 0
            u.mem_write(self.USIO_STATUS, bytes([0x04]))     # 非 0 = 就绪
            u.mem_write(self.USIO_DATA,
                        (self.matrix_groups[sel] & 0xFFFF).to_bytes(2, "little"))
            self.matrix_fixes += 1
            self._matrix_events.append(sel)

        from unicorn import UC_HOOK_MEM_WRITE
        self._matrix_hooks = [
            uc.hook_add(UC_HOOK_MEM_WRITE, on_write, 1, 0,
                        self.USIO_DATA, self.USIO_DATA + 2),
            uc.hook_add(UC_HOOK_CODE, on_code),
        ]

    def set_matrix_group(self, group: int, bitmap: int) -> None:
        self.matrix_groups[group] = bitmap & 0xFF

    # ---- 抓函数入参 ---------------------------------------------
    def watch_call(self, address: int) -> None:
        """记录某个函数入口第一次被调用时的 r0（用来抓固件自己建的对象）。"""
        if not hasattr(self, "_watched"):
            self._watched = {}

            def on_code(u, addr, size, user):
                if addr in self._watched and self._watched[addr] is None:
                    self._watched[addr] = u.reg_read(UC_ARM_REG_R0)

            self.uc.hook_add(UC_HOOK_CODE, on_code)
        self._watched.setdefault(address, None)

    def captured(self, address: int):
        return getattr(self, "_watched", {}).get(address)

    # ---- 待办：高层「读一次按键」接口 ------------------------------
    # 试过一版 prepare_keys() / set_key() / read_keys()，但抓到的构造器入口
    # 与「对象字段填好」之间有先后顺序问题（[this+0x80] 有时还是 0），
    # 夜间时间不够把它测扎实，先撤掉，避免留下半成品 API。
    # 现在请按 tests/test_secondcore.py 里的 _setup_full() 写法直接抓对象：
    #   core.watch_call(0x0209C210) -> core.captured(0x0209C210) 得到 this
    # 然后 core.call(0x0209C720, [this, 0]) / core.call(0x0209BFE8, [mtx, g])。
    # 已知地址（实测）：S1=0xD000200C.0x10  AF=0xD0002054.0x01  S2=0xD0002054.0x02

    # ---- 资源登记表 ---------------------------------------------
    REGISTRY = 0x40006944
    REGISTRY_SLOTS = 0x13D

    def u32(self, addr: int):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 4)), "little")
        except Exception:
            return None

    def u8(self, addr: int):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 1)), "little")
        except Exception:
            return None

    def registry(self) -> dict:
        """资源 id -> (对象地址, 数据寄存器地址, 掩码)。"""
        out = {}
        for i in range(self.REGISTRY_SLOTS):
            obj = self.u32(self.REGISTRY + i * 12 + 8)
            if obj:
                out[i] = (obj, self.u32(obj + 0x10), self.u32(obj + 0x24))
        return out
