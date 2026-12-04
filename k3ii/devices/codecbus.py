
"""音频编解码器总线控制器（0x30013000）。

全部偏移来自实测（_analysis 下的取证脚本，见下），不是猜的：

  0x02754DF0  启动一次传输：  ldr r1,[r0] / bic r1,r1,#1 / orr r1,r1,#0x80 / str r1,[r0]
  0x02754DD8  结束/空闲：      bic #0x80 / orr #1
  0x02754FD8  读「忙」位：     ldr r0,[r0,#0x18] / ldr r0,[r0] / ubfx r0,r0,#7,#1
  0x027550C4  读状态 bit7      ldr r0,[r0,#0x1c] / ldr r0,[r0] / ubfx #7,#1
  0x027550D4  读状态 bit6
  0x027550E4  读状态 bit5
  0x027550F4  读状态 bit4

对象里 +0x18 指向控制寄存器（0x30013000），+0x1C 指向状态寄存器（0x30013004）。

【HYPOTHESIS H-CODEC-04】控制寄存器写 bit7 = 启动一次传输；传输完成时状态寄存器
的 bit7 置 1（bit6/5/4 是错误类标志，本模型不置位）。

依据（实测）：
  * 整个 20M 条指令里，0x30013004 被读 447 次、**值恒为 0**；
  * 读它的是 0x027550C8（取 bit7）与 0x027550E8（取 bit5），即驱动在两个
    「就绪/完成」判断上永远得到「没完成」；
  * 与此同时控制寄存器 0x30013000 的 bit7 已经被启动例程置上（读回 0x91 等值）；
  * 结果就是 AudioC 的 SetReg 每次都被判失败，控制台打出 73 次
    "[Err][AudioC]SetReg() SetReg failed.."。

未在真机确认。

【补充实测·模型只对了一半】加上本模型后，SetReg 仍然失败，但控制台多出一条
新的诊断：

    [Err][AudioC]ReceiveRegData() Wait interrupt requeste time over.

也就是说**传输完成是靠中断通告的**，不是只靠状态位。

【更正后再更正·19:45】下面这段曾经写过的「空指针」结论是错的，保留原文只作记录：
包装对象在 0x40B2F998，而**总线对象是 [r4]**（0x0281E764 第一条就是 ldr r0,[r0]），
正确读出 [bus+0x18] = 0x30013000、*0x30013000 = 0x11（bit0 已置位）。
所以本设备**确实**在这条路径上，完成位也已生效。

原始（错误的）记录如下：

继续追下去发现：AudioC 那条等待循环读的根本不是本设备。
实测在 0x0281E804（等待循环里读控制位的地方）抓到的对象是 0x40B2F998，
它的 **+0x18 = 0**，于是读的是地址 0（返回的是向量表字节 0xE59FF018），
控制位永远是 0，512 次之后超时并打印 "SendRegData() ... No4"。

**所以 AudioC 失败的根因不是「本设备的状态位没建模」，而是「那个总线对象的
寄存器指针是空的」。** 本类因此目前对 AudioC 路径没有实际作用，
保留它是因为：它正确描述了 0x30013000 这块硬件（另一处初始化确实按它写），
而且一旦总线对象的指针被正确初始化，本类就是它该有的行为。
下一轮应当去查 0x40B2F998 这个对象是谁构造的、+0x18 为什么没被赋值。
"""

from ..bus.device import Device

CTRL = 0x00             # 控制寄存器
STATUS = 0x04           # 状态寄存器
START_BIT = 0x80        # 控制寄存器 bit7 = 启动一次传输
DONE_BIT = 0x80         # 状态寄存器 bit7 = 传输完成


class CodecBus(Device):
    name = "codecbus"
    base = 0x30013000
    size = 0x1000

    def __init__(self) -> None:
        super().__init__()
        self.transfers = 0

    def write(self, off: int, value: int, size: int = 4):
        o = off & ~3
        self.accesses += 1
        self.set_word(o, value)
        if o == CTRL and (value & START_BIT):
            # 传输立即完成：
            #   * 控制寄存器 bit0 = 「空闲/完成」——启动例程 0x02754DF0 显式把它清掉
            #     (bic #1 / orr #0x80)，而 0x02754F8C 读的正是这个 bit0；
            #     0x02754DD8（收尾例程）做的就是把 bit0 重新置 1。
            #   * 状态寄存器 bit7 = 「完成」，0x0281E720 用它判成功。
            self.transfers += 1
            # 完成后：bit0 = 1（空闲/完成）、bit7 = 0（不再忙）。
            # 0x02754DD8 收尾例程做的正是 bic #0x80 / orr #1，两位一起变；
            # 而 0x0281E6DC 把「bit7 != 0」直接当错误（bne 0x281E718），
            # 所以只置 bit0 不清 bit7 是无效的。
            self.set_word(CTRL, (self.word(CTRL) & ~0x80) | 0x01)
            # 状态寄存器 bit7 = 「中断仍挂着」。0x0281EA1C 的等待循环是
            #     bl 0x027550C4 / cmp r0,#0 / bne 0x281E8E4   <- bit7 != 0 就继续等
            # 也就是它等 **bit7 变 0**（中断被处理掉）。真机上由 ISR 清；
            # 我们没有 ISR，所以模型里让它一开始就是 0。
            self.set_word(STATUS, self.word(STATUS) & ~(0x80 | 0x70))
            return [(CTRL, bytes(self.mem[CTRL:CTRL + 4])),
                    (STATUS, bytes(self.mem[STATUS:STATUS + 4]))]
        return None


def all_devices():
    return [CodecBus()]
