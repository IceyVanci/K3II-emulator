"""ARMv7-A 执行器。

三个必须记住的实测事实：
1. Unicorn 默认 CPU 模型是 Cortex-A15（MIDR 0x412FC0F1），固件的 CPU 门禁要 0xC090，
   不显式设成 A9 会让固件**静默走进第二核等待路径**并自旋。见 probe_unicorn.py。
2. 复位入口 0x02000200，装载基址 0x02000000。
3. 未注册地址一律不映射，靠 UC_HOOK_MEM_UNMAPPED 接管——这样「未知访问日记」
   不是附加功能，而是执行路径本身。

地址映射不写在这里：见 k3ii/board/k3ii.json。改映射不需要改执行器（GFX 的教训）。
"""

import collections

from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE,
                     UC_HOOK_MEM_WRITE, UC_HOOK_MEM_UNMAPPED, UC_MEM_FETCH, UC_MEM_READ,
                     UC_MEM_WRITE, UC_MEM_READ_UNMAPPED, UC_MEM_WRITE_UNMAPPED,
                     UC_MEM_FETCH_UNMAPPED, UcError)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_CPU_ARM_CORTEX_A9)

from ..board import build_devices, load as load_board
from . import cpsr as C
from ..bus import journal as J
from ..bus.memory import LazyRam
from ..bus.router import Router
from ..bus.space import AddressSpace
from .exceptions import ExceptionUnit

PAGE = 0x1000
_REG_BASE = UC_ARM_REG_R0


def _align_up(n: int, a: int = PAGE) -> int:
    return (n + a - 1) // a * a


class Cpu:
    def __init__(self, image: bytes, mode: str = "strict", with_devices: bool = True,
                 board_name: str = "k3ii", board: dict = None,
                 track_pages: bool = False) -> None:
        if mode not in ("strict", "discovery", "relaxed"):
            raise ValueError("mode must be strict|discovery|relaxed")
        self.mode = mode
        self.image = image
        self.board = board or load_board(board_name)
        self.image_base = self.board["image_base"]
        self.reset_entry = self.board["reset_entry"]
        self.space = AddressSpace()
        self.journal = J.Journal()
        self.filled: list = []          # discovery/relaxed 下自动补出来的页
        self.ins = 0
        self.max_ins = 0          # run() 会设置；这里给初值，好让"恢复后直接单步"能跑
        self._stop_reason = ""
        # 第二核（C-Core）正在跑时为 True。见 k3ii/engine/dualcore.py。
        # 这时 _on_code 只做「共享硬件的延迟修正」，不能把 A9 的中断/定时器/计数算进去。
        self.aux_active = False
        self.tail_pc = collections.deque(maxlen=256)   # 最近执行的 PC，用于定位死等循环
        self.journal_marks = []                        # (ins, len(journal)) 前进刻度
        self._cpsr_pending = None                      # MSR 语义修补的延迟回写
        self.cpsr_fixes = 0
        self._wfi_resume = None                        # WFI 醒来后应从哪条继续
        self.wfi_count = 0
        # 系统 tick 的中断号：**29**，不是 27。
        # 27（0x1B）是配置块 0x02153550 里的常量，曾经照它建模，结果：
        #   每中断记录表里 irq27 的 +0x0C（专用中断栈/上下文）= 0，
        #   中断进去只被「记一下号码」就返回 —— 内核时间基恒为 0，所有超时到不了期。
        # 全表 161 条记录里**只有 irq29 非零**（+0x0C = 0x40A17008 专用栈）。
        # 换成 29 之后（20M 条指令）：内核时间 0 -> 196（每 tick 加 1）、
        # WFI 165 次 -> 4 次、INIT 的 TCB 状态从 2（挂着）变 1（在跑）。
        # 见 docs/PENTAX-K3II-内核时间基冻结-2026-11-28.md 第 11 节。
        self.timer_irq = 29
        self.timer_ticks = 0
        # 定时器模型默认关闭：实测「按固件写的 100000 周期让它自由跑」会让 boot
        # 在 935,649 处早早跑飞（连 Root 都打不出来）。它是正确的硬件补全，
        # 但当前 boot 还接不住，所以必须是显式开关，不能默认打开污染基线。
        self.timer_enable = False
        self.timer_start = 0
        self.irq_period = 0        # >0 时每 N 条指令注入一次 IRQ（按指令计，不按墙钟）
        self.irq_number = 0
        self.irq_start = 0         # 只在指令数 >= 此值之后才注入（派发表填好之后才开始）
        self.irqs_raised = 0
        self.irqs_taken = 0
        self._irq_due = False
        self._due_irq = 0
        # 电平中断的挂起副本：中断线一旦拉高，就一直保持到被应答为止，
        # 不是只在「触发它的那一条指令」上有效。见 _arm_irq 的说明。
        self._pending_irq = None
        # 写页跟踪（快照用）。默认关闭：实测钩子开销 6%（3.5M 条 7.16 -> 7.62 s），
        # 基线不该为一个可选功能付这笔钱。见 engine/snapshot.py。
        self.dirty_pages = set()
        self.pages_tracked = False
        # 快照模块存取「Python 绑定未导出的 CP15 寄存器」时，会注入两条指令，
        # 期间必须让 _on_code 完全静默（不计数、不判中断、不判 max_ins）。
        self._probing = False

        self.mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)

        size = _align_up(len(image))
        self.space.add("image", self.image_base, size)
        self.mu.mem_map(self.image_base, size)
        self.mu.mem_write(self.image_base, image)

        for e in self.board["sram"]:
            self.space.add(e["name"], e["base"], e["size"])
            self.mu.mem_map(e["base"], e["size"])

        self.rams = []
        for e in self.board["ram"]:
            self.space.add(e["name"], e["base"], e["size"])
            ram = LazyRam(e["name"], e["base"], e["size"])
            ram.map_into(self.mu)
            self.rams.append(ram)
        self.ram = self.rams[0]
        # 关键：让 Uc 持有惰性 RAM 的强引用。
        # 否则 Cpu 被回收时 self.rams 可能先于 self.mu 释放，Uc 里的竟然是已释放内存，
        # 下一次 mem_map 就会 access violation（实测：pytest 退出时偶发崩溃）。
        self.mu._lazy_keepalive = self.rams

        bm = self.board["boot_mirror"]
        self.space.add(bm["name"], bm["base"], bm["size"])

        self.router = Router(self.mu)
        self.router.image_range = (self.image_base, self.image_base + size)
        if with_devices:
            for dev in build_devices(self.board):
                self.router.add(dev)
            self.router.install()
        # 设备若需要「谁在执行这条指令」（DPU 记录上传写的 pc/ins），从路由器取；
        # 设备自己不持有 Cpu 引用——快照会把设备 __dict__ 整体 JSON 化，引用塞不进去。
        self.router.cpu = self

        self.exc = ExceptionUnit(self.mu, journal=self.journal, image=image,
                                 image_base=self.image_base)
        self.exc.install()

        # Unicorn 的 A9/A8 模型不清 F 位，必须自己补（见 engine/cpsr.py）
        self.msr_sites = C.scan(image, self.image_base)
        self.wait_sites = C.scan_wait(image, self.image_base)
        # 定时器就在 0xF8100600（与中断控制器同一个设备对象）
        self.timer = None
        for d in self.router.devices:
            if hasattr(d, "timer_period"):
                self.timer = d
                break

        self.mu.hook_add(UC_HOOK_MEM_UNMAPPED, self._on_unmapped)
        self.mu.hook_add(UC_HOOK_CODE, self._on_code)

        if track_pages:
            self.enable_tracking()

    # ---- 快照支持 ---------------------------------------------------
    def enable_tracking(self) -> None:
        """打开写页跟踪。之后 dirty_pages 记录所有被写过的 4 KiB 页号。"""
        if self.pages_tracked:
            return
        self.dirty_pages = set()
        self.mu.hook_add(UC_HOOK_MEM_WRITE, self._on_page_write)
        self.pages_tracked = True

    def _on_page_write(self, uc, access, address, size, value, user):
        if self._probing:
            return
        self.dirty_pages.add(address >> 12)

    # ---- hooks -------------------------------------------------
    def _kind(self, access: int) -> str:
        # unmapped 钩子给的是 *_UNMAPPED 常量（20/21/22），不是 READ/WRITE/FETCH（16/17/18）
        table = {
            UC_MEM_READ: J.READ, UC_MEM_WRITE: J.WRITE, UC_MEM_FETCH: J.FETCH,
            UC_MEM_READ_UNMAPPED: J.READ, UC_MEM_WRITE_UNMAPPED: J.WRITE,
            UC_MEM_FETCH_UNMAPPED: J.FETCH,
        }
        return table.get(access, "?")

    def _on_unmapped(self, uc, access, address, size, value, user):
        page = address & ~(PAGE - 1)
        reg = self.space.find(address)
        if reg is not None:
            # 落在已登记区域却仍然未映射，说明映射与登记不一致 —— 必须显式报出
            self.journal.add(ins=self.ins, pc=uc.reg_read(UC_ARM_REG_PC), kind=self._kind(access),
                             addr=address, size=size, value=value or 0,
                             region=reg.name, reason="mapping-inconsistency")
            self._stop_reason = "mapping-inconsistency"
            return False

        if self.mode == "strict":
            self.journal.add(ins=self.ins, pc=uc.reg_read(UC_ARM_REG_PC), kind=self._kind(access),
                             addr=address, size=size, value=value or 0,
                             region="UNMAPPED", reason="strict-reject")
            self._stop_reason = "strict-unknown-access"
            return False

        # discovery / relaxed：补零页后继续，并留下痕迹
        reason = "discovery-fill" if self.mode == "discovery" else "relaxed-fill"
        self.journal.add(ins=self.ins, pc=uc.reg_read(UC_ARM_REG_PC), kind=self._kind(access),
                         addr=address, size=size, value=value or 0,
                         region="UNMAPPED", reason=reason)
        try:
            self.mu.mem_map(page, PAGE)
            self.filled.append(page)
        except UcError:
            pass
        return True

    def _on_code(self, uc, address, size, user):
        if self._probing:
            return
        if self.router.devices:
            self.router.flush()      # 应用上一条写指令登记的延迟修正
        # MSR -> CPSR 语义修补：上一条若是 MSR，就在这里按 ARM 语义回写。
        # 只在执行器算出的值与语义值不一致时才写（自校验，不乱改）。
        if self._cpsr_pending is not None:
            want = self._cpsr_pending
            self._cpsr_pending = None
            if uc.reg_read(UC_ARM_REG_CPSR) != want:
                uc.reg_write(UC_ARM_REG_CPSR, want)
                self.cpsr_fixes += 1
        # 第二核在跑：共享内存与共享外设照旧（上面的 router.flush 必须保留），
        # 但 A9 的指令计数、定时器、中断投递一律不参与 —— 那些是投给 A9 的。
        if self.aux_active:
            if address in self.wait_sites:
                # 第二核执行 WFI：它就是在等事件。如实停下，交给调用者决定。
                self._stop_reason = "aux-wfi"
                uc.emu_stop()
            return
        # 电平中断：只要线上有挂起、且 CPSR.I 是清的，就一定能在**下一条指令之前**取走。
        # 原先只在「周期整数点那一条指令」上试探 I 位，而空闲循环留给 I=0 的窗口
        # 只有 1 条指令（0x02151A30 msr cpsr_c,#0x13 清 I，0x02151A34 立刻置 I），
        # 于是每个 tick 都在 I=1 的那一刻被试探、然后被静默丢掉。
        if self._pending_irq is not None and not (uc.reg_read(UC_ARM_REG_CPSR) & 0x80):
            self._irq_due = True
            self._due_irq = self._pending_irq
            self._pending_irq = None
            uc.emu_stop()
            return
        site = self.msr_sites.get(address)
        if site is not None:
            cond, mask, is_reg, operand, is_spsr = site
            # msr spsr_* 不能套用 CPSR 的修正：那条指令写的是 SPSR，
            # 修正值写进 CPSR 会直接改掉处理器模式（曾经真的犯过这个错）。
            if not is_spsr:
                old = uc.reg_read(UC_ARM_REG_CPSR)
                if C.cond_holds(cond, old):
                    if is_reg:
                        val = uc.reg_read(_REG_BASE + operand)
                    else:
                        val = C.ror(operand & 0xFF, ((operand >> 8) & 0xF) * 2)
                    self._cpsr_pending = C.apply(old, mask, val)
        # WFI/WFE：等价于「等到下一个中断事件」。
        # 没有配置中断源时，这是真的会永远等下去 —— 如实停下并报 idle-wfi，
        # 而不是把它当作「程序跑完了」。
        if address in self.wait_sites:
            self.wfi_count += 1
            period = self._next_wake_period()
            if period:
                # 按指令计数快进到下一个 tick（确定性，不受墙钟影响）。
                # 减 1 是因为下一条指令的钩子会先做 self.ins += 1，
                # 不减的话会永远错过 tick 的整数点。
                self.ins = ((self.ins // period) + 1) * period - 1
                self._wfi_resume = address + 4
            else:
                self._stop_reason = "idle-wfi"
            uc.emu_stop()
            return
        self.tail_pc.append(address)
        self.ins += 1
        # 定时器：固件真的写过 +0x600/+0x608（0x02144078..0x02144090），
        # 所以这不是替它编事件，而是补上硬件本该有的周期中断。
        # 计数到指令数 1:1 映射（H-TIMER-RATE），保证确定性。
        if self.timer_enable and self.timer is not None and self.ins >= self.timer_start:
            period = self.timer.timer_period()
            # 只有中断控制器里这条线被真正打开过，才允许投递
            armed = self.timer.line_enabled(self.timer_irq)
            if period and armed and self.ins % period == 0:
                self.timer.timer_tick()
                self.timer_ticks += 1
                self.irqs_raised += 1
                self._arm_irq(uc, self.timer_irq)
        if (self.irq_period and self.ins >= self.irq_start
                and self.ins % self.irq_period == 0):
            self.irqs_raised += 1
            # 在代码钩子里改 PC 是无效的（实测：PC 会被当前指令覆盖），
            # 所以这里只登记「该发中断了」并让出执行器，由 run() 在钩子之外完成进入。
            self._arm_irq(uc, self.irq_number)
        if self.max_ins and self.ins >= self.max_ins:
            self._stop_reason = "max-instructions"
            uc.emu_stop()

    def _next_wake_period(self) -> int:
        """WFI 之后多久会有下一个事件把我们叫醒；0 表示永远不会。"""
        if self.irq_period:
            return self.irq_period
        if self.timer_enable and self.timer is not None:
            p = self.timer.timer_period()
            if p and self.timer.line_enabled(self.timer_irq):
                return p
        return 0

    def resume(self, max_ins: int) -> dict:
        """从当前 PC 继续跑。

        快照恢复后必须用这个，而不是 run()：run() 默认从复位入口重头开始。
        """
        return self.run(entry=self.mu.reg_read(UC_ARM_REG_PC), max_ins=max_ins)

    # ---- 中断注入（P4：定时器/中断链路的最小可用形态） -----------------
    def _arm_irq(self, uc, number: int) -> bool:
        """拉高一条中断线，并尝试当场取走；返回是否让出了执行器。

        硬件语义：中断线是**电平**的——定时器一溢出就一直拉着，直到被应答。
        所以 I 位是清的就必然在下一指令前进入；I 位置位时线仍然拉着，
        只是取不走，等下一次清 I 的指令再进（这就是 _pending_irq 的用途）。
        """
        self._ic_pending(number)
        if uc.reg_read(UC_ARM_REG_CPSR) & 0x80:
            return False            # I 置位：线保持拉高，等窗口
        self._irq_due = True
        self._due_irq = number
        self._pending_irq = None
        uc.emu_stop()
        return True

    def _ic_pending(self, number: int) -> None:
        """把中断号写进中断控制器状态字 0xF810010C（IRQ 入口读的就是它）。"""
        if self._pending_irq is None:
            self._pending_irq = number
        for d in self.router.devices:
            if d.base == 0xF8100000 and hasattr(d, "raise_irq"):
                d.raise_irq(number)
                try:
                    self.mu.mem_write(d.base + d.IRQ_STATUS,
                                      bytes(d.mem[d.IRQ_STATUS:d.IRQ_STATUS + 4]))
                except Exception:
                    pass
                return

    def raise_irq(self, number: int = 0) -> bool:
        """在**钩子之外**发起一次 IRQ。CPSR.I 置位时会被如实忽略（不打断临界区）。"""
        self.irqs_raised += 1
        self._ic_pending(number)
        if self.exc.enter_irq(number):
            self.irqs_taken += 1
            self._pending_irq = None    # 已取走 = 线已应答
            return True
        return False

    # ---- run ---------------------------------------------------
    def run(self, entry: int = None, max_ins: int = 10000) -> dict:
        entry = self.reset_entry if entry is None else entry
        self.max_ins = max_ins
        # 每次 run() 的停因是本次的输出，必须清掉上一条。
        # 不清的话「接着上次继续跑」会在第一次让出后立刻 break（实测：快照恢复后
        # 只前进了一个 tick 就停，看起来像状态没恢复，其实是停因残留）。
        self._stop_reason = ""
        error = None
        pc = entry
        # 分块执行：中断进入必须在钩子之外完成，所以「让出 → 进入异常 → 从向量继续」
        # 是一个显式的循环，而不是在钩子里偷改 PC。
        while True:
            try:
                self.mu.emu_start(pc, 0, 0, 0)
            except UcError as exc:
                error = str(exc)
                self._stop_reason = self._stop_reason or "uc-error"
                break
            if self._wfi_resume is not None:
                resume = self._wfi_resume
                self._wfi_resume = None
                wake_irq = self.timer_irq if (self.timer_enable and not self.irq_period)                     else self.irq_number
                self._ic_pending(wake_irq)
                if self.mu.reg_read(UC_ARM_REG_CPSR) & 0x80:
                    # CPSR.I 置位：按架构语义，WFI **仍然会被中断事件唤醒**，
                    # 只是不会把中断取走。所以应该继续执行下一条，
                    # 中断留在控制器里等 I 清掉。原先在这里停住是不对的。
                    self.mu.reg_write(UC_ARM_REG_PC, resume)
                    pc = resume
                    continue
                if not self.raise_irq(wake_irq):
                    self._stop_reason = "idle-wfi-masked"
                    break
                pc = self.mu.reg_read(UC_ARM_REG_PC)
                continue
            if self._stop_reason:
                break
            if self._irq_due:
                self._irq_due = False
                # 必须用「这次真正触发的那条线」，否则会把中断控制器状态字
                # 覆盖成 irq_number 的默认值 0，固件于是去跑中断 0 的处理程序。
                self.raise_irq(self._due_irq)
                pc = self.mu.reg_read(UC_ARM_REG_PC)
                continue
            break
        self.journal_marks.append((self.ins, len(self.journal.records)))
        uart = ""
        for d in self.router.devices:
            if hasattr(d, "get_text"):
                uart = d.get_text()
        return {
            "mode": self.mode,
            "board": self.board["name"],
            "console_chars": len(uart),
            "instructions": self.ins,
            "pc": "0x%08X" % self.mu.reg_read(UC_ARM_REG_PC),
            "stop_reason": self._stop_reason or "trap-or-done",
            "error": error,
            "journal": len(self.journal.records),
            "filled_pages": len(self.filled),
            "device_writes": self.router.writes,
            "console": uart[:4000],
            "hot_reads": self.router.hot_reads(8),
            "exceptions": self.exc.summary(),
            "cpsr_fixes": self.cpsr_fixes,
            "wfi": self.wfi_count,
            "timer_ticks": self.timer_ticks,
            "timer_irq": self.timer_irq,
            "irq": {"raised": self.irqs_raised, "taken": self.irqs_taken,
                    "period": self.irq_period, "number": self.irq_number},
        }
