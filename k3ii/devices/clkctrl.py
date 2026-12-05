"""时钟 / 复位 / 跨域握手块（P2 的第一个设备）。

全部偏移来自实测取证（_analysis/T3-clkblock.md），不是猜的。

Unicorn 要求区域 4 KiB 对齐，而 0xF8100600 不是页首，所以按页区间切成两块：
  0xF8100000 + 0x2000   覆盖 0x000..0x1FFF（含 0x0600 子块与 0x10C）
  0xF8102000 + 0x1000   覆盖 0xC00/0xC04 与 0x730..0x7FC

关键语义（都有实测依据）：
  * 0xF8100604：固件写 0x6E 后**轮询直到读回 0**（0x022E6C24）。→ 写入即被消费。
  * 0xF810010C：IRQ 路径读它，等于 0x3FF 就直接返回（视为「无中断」）。→ 默认 0x3FF。
  * 0xF810000C：全镜像无写入，必须返回确定值。→ 先给 0（若阻塞再调整，属【推断】）。
"""

from ..bus.device import Device


class ClockBlock(Device):
    name = "clk-reset"
    base = 0xF8100000
    size = 0x2000

    CONST = {0x00C: 0x00000000, 0x10C: 0x000003FF}
    CONSUME = {0x604}

    # 中断控制器的「状态 / 应答」这一对寄存器是实测出来的（_analysis/probe_irq.py）：
    #   IRQ 入口 0x02000044:
    #       0200004C  ldr lr,[pc,#0x2c]  -> lr = [0x02000080] = 0xF810010C   <- 状态
    #       02000050  ldr r3,[lr]       -> r3 = 状态字
    #       02000054  movw ip,#0x3ff / cmp r3,ip / ldmeq sp!,{r3,ip,pc}^   <- 0x3FF = 无中断
    #       02000064  and ip,#0x3FF / cmp ip,#0xF / bhi skip
    #       02000070  ldr lr,[pc,#0xc]  -> lr = [0x02000084] = 0xF8100110   <- 应答
    #       02000074  str r3,[lr]       <- 把中断号写回去 = 应答
    #       02000078  add ip,ip,#0x20 / ldr pc,[0x02000040]                <- 分发
    # 所以状态在 0x10C、应答在 0x110，两者不是同一个寄存器（原先记反过一次）。
    IRQ_STATUS = 0x10C
    IRQ_ACK = 0x110
    NO_IRQ = 0x3FF

    # ---- 定时器（实测）------------------------------------------------
    # 0x02144078..0x02144090 的一串写在启动期被执行过：
    #     +0x60C <- 1
    #     +0x600 <- 0x1869F   (99999)
    #     +0x604 <- 0x1869F
    #     +0x608 <- 7
    # 形态是标准的「加载值 / 比较值 / 控制（使能+中断+周期） / 清中断」四件套，
    # 所以定时器就在 0xF8100600。加载值 100000 与配置块里的 400 MHz 相容。
    TIMER_LOAD = 0x600
    TIMER_CMP = 0x604
    TIMER_CTRL = 0x608
    TIMER_ACK = 0x60C
    TIMER_ENABLE = 0x1

    # ---- 定时器投递门控（语义已更正，见下）------------------------------
    # 【历史观测】固件从 ins≈715,446 起才开始写 0xF8101100..0xF810111F 这一片，
    # 其中 0x1100 在 715,446 处写入了 0x08000000（bit27）。
    # 我们据此做「使能门控」：位没置起来之前不投递定时器中断。
    # 实测效果是对的 —— 不加门控时 tick 落在中断表还没准备好的时候，会把 boot 打飞；
    # 加了门控之后投递时机才和硬件一致。**这段代码保留，行为不变。**
    #
    # 【撤回：语义解释】此前把这片叫「逐位置 1 的中断使能寄存器」，
    # 并推断“位 27 = 定时器中断被打开”。2026-12-05 的反汇编证明这个解释是错的：
    #   0x02122A08 是「置位第 n 位」函数，核心三行是
    #       位图[ n/32 ] |= 1 << (n % 32)          （0x02122A2C..0x02122A44）
    #   而它写的目的地 r3 = 0xF8101000，所以 0xF8101100 起是**固件自己维护的软件位图**
    #   （最多 1024 位），不是外设寄存器。
    # 因此：这里的位 16/27/29/30/31 是「被置位的编号」，其含义**未知**；
    #       之前由它推出的“缺设备中断”结论已撤回。
    # 保留 en_regs 只是为了继续观测（纯记录，不参与任何行为判断）。
    EN_WINDOW = (0x1100, 0x1120)

    def __init__(self) -> None:
        super().__init__()
        for off, val in self.CONST.items():
            self.set_word(off, val)
        self.pending = self.NO_IRQ
        self.timer_load = 0
        self.timer_ctrl = 0
        self.timer_ticks = 0
        self.irq_enable_bits = 0
        # 【纯记录】8 个使能寄存器各自的值。
        # 真实硬件在 0xF8101100..0xF810111C 有 8 个独立寄存器，而 irq_enable_bits
        # 把所有写进去的位 OR 成一个字（仅供 line_enabled 用，行为保持原样）。
        # 这里额外逐寄存器记录，便于判断每个位属于哪一组；不参与任何行为判断。
        self.en_regs = [0] * 8

    # ---- 定时器 ------------------------------------------------------
    def timer_period(self) -> int:
        """每多少个计数溢出一次；0 表示未启动。"""
        if not (self.timer_ctrl & self.TIMER_ENABLE):
            return 0
        return max(1, (self.timer_load + 1) & 0xFFFFFFFF)

    def timer_tick(self) -> None:
        self.timer_ticks += 1

    def line_enabled(self, irq: int) -> bool:
        return bool(self.irq_enable_bits & (1 << (irq & 31)))

    def raise_irq(self, number: int) -> None:
        self.pending = number & 0x3FF
        self.set_word(self.IRQ_STATUS, self.pending)

    def write(self, off: int, value: int, size: int = 4):
        o = off & ~3
        self.accesses += 1
        if self.EN_WINDOW[0] <= o < self.EN_WINDOW[1]:
            # 逐位置 1 的使能寄存器：写进去的位就是被打开的中断线
            self.irq_enable_bits |= value & 0xFFFFFFFF
            # 【纯记录】同时逐寄存器保存（不改变上面这行累积语义，基线不受影响）
            idx = (o - self.EN_WINDOW[0]) // 4
            regs = getattr(self, "en_regs", None)
            if regs is not None and 0 <= idx < len(regs):
                regs[idx] = value & 0xFFFFFFFF
            self.set_word(o, value)
            return None
        if o == self.TIMER_LOAD:
            self.timer_load = value & 0xFFFFFFFF
            self.set_word(o, value)
            return None
        if o == self.TIMER_CTRL:
            self.timer_ctrl = value
            self.set_word(o, value)
            return None
        if o == self.TIMER_ACK:
            self.pending = self.NO_IRQ
            self.set_word(self.IRQ_STATUS, self.NO_IRQ)
            self.set_word(o, value)
            return [(self.IRQ_STATUS, self.NO_IRQ.to_bytes(4, "little"))]
        if o in self.CONSUME:
            # 命令寄存器：写入即完成，读回 0
            self.set_word(o, 0)
            return [(o, (0).to_bytes(4, "little"))]
        if o == self.IRQ_ACK:
            # 写应答 = 该中断已经取走，状态回到「无中断」
            self.pending = self.NO_IRQ
            self.set_word(self.IRQ_STATUS, self.NO_IRQ)
            self.set_word(o, value)
            return [(self.IRQ_STATUS, self.NO_IRQ.to_bytes(4, "little"))]
        self.set_word(o, value)
        return None


class ClockHandshake(Device):
    """0xF8102000 块。

    【HYPOTHESIS】0x77C / 0x7BC / 0x7FC 三个偏移被固件「写完后立即读回」，
    且 0x02212854C 处的轮询要求读回 0（实测读 102,002 次）。
    故按「自清零完成标志」建模：写入即完成，读回恒 0。
    该语义未经证实，属具名假设 H-CLK-77C。

    【HYPOTHESIS H-CLK-730】0x730 是同一族的第 4 个握手寄存器。
    依据是调用点 0x0272C828（实测，编译期常量池 0x0272CE78 唯一一处引用）：
        ldr r1,=0xF8102730
        ldr r0,[r1] / cmp r0,#1 / beq   <- 先等空闲（!= 1）
        mov r0,#1 / str r0,[r1]         <- 触发
        ldr r0,[r1] / cmp r0,#1 / beq   <- 再等空闲（!= 1）
    整段没有任何解锁写，「写 1 → 等它消失」因此只能是硬件握手而不是互斥量；
    它紧挨着 0x77C/0x7BC/0x7FC 的三个 flush 例程（0x0272C78C/7C0/7F4 写 0x8000
    后逐位右移等待清除），语义同族。故并入 SELF_CLEAR。
    实测阻塞点：#2,000,000 条指令处该地址被读 458,687 次，值恒 0，卡在 0x0272C848。
    """

    name = "clk-handshake"
    base = 0xF8102000
    size = 0x1000

    SELF_CLEAR = {0x730, 0x77C, 0x7BC, 0x7FC}

    def write(self, off: int, value: int, size: int = 4):
        o = off & ~3
        self.accesses += 1
        if o in self.SELF_CLEAR:
            self.set_word(o, 0)
            return [(o, (0).to_bytes(4, "little"))]
        self.set_word(o, value)
        return None


def all_devices():
    return [ClockBlock(), ClockHandshake()]
