"""USIO 串口（固件控制台）。

已有实测（_analysis/probe_usio.py，编译期直接可核对）：

  TX 例程 0x02707380:
      02707380  ldr  r1,[pc,#0x214]      ; r1 = 0x30080000
      02707384  ldrh r2,[r1,#0x54]       ; 读回数据寄存器（16 位）
      02707388  bfi  r2, r0, #0, #9      ; 9 位数据域换成待发字节
      0270738C  strh r2,[r1,#0x54]       ; 发出
      02707390  ldrb r0,[r1,#0x5d]       ; 状态字节
      02707394  tst  r0,#4               ; bit2 = 发送就绪
      02707398  beq  0x02707390          ; 未就绪就自旋

泵在 #3,000,000 条指令处卡在 0x02707398：0x3008005D 被读 770,794 次、值恒 0。
所以「0x5D bit2 恒为 1」不是为了放行而编的假象，而是发送例程唯一等待的条件；
反过来，一旦 bit2 置位，写进 0x54 的字节就是固件真实想输出的字符。

【HYPOTHESIS H-USIO-5D】0x5D 是状态寄存器，bit2 = TX 就绪，恒 1。
依据：等待点是 tst r0,#4，且发送是把数据写进 0x54 的 9 位域（标准 UART 形态）。
未经真机确认；若后续读出的字符不是可读文本，优先怀疑本假设而不是镜像解码。

【HYPOTHESIS H-USIO-51】0x51 是线路控制寄存器（例程 0x02707370 读-改-写 bit0）。
本模型只保留影子内存，不解释位含义。
"""

from ..bus.device import Device

TX_DATA = 0x54          # 9 位发送数据域
STATUS = 0x5D           # 状态字节
# 【HYPOTHESIS H-USIO-13】+0x13 是同族的第二个状态字节，bit2 与 +0x5D 同义（发送就绪）。
# 依据（实测）：irq=29 跑到 15M..20M 区间，0x02518754 无超时自旋——
#     02518754  ldr r0,[r4,#0x18] / bl 0x026CA97C / cmp r0,#0 / beq 0x02518754
#   而 0x026CA97C 是 ldr r0,[r0,#0x24] / ldrb r0,[r0] / ubfx r0,r0,#2,#1 / bx lr，
#   实测它读的地址就是 0x30080013，5M 条指令内读了 518,359 次、值恒 0x00。
# 同一个 USIO 块的 +0x5D bit2 已经被 H-USIO-5D 认定为「发送就绪」，
# 两处测试的都是 bit2，故按同义处理。未经真机确认。
STATUS2 = 0x13
# 【H-USIO-RX-LOOP】0x14 是 DPU 串行口收发数据寄存器（写进去能读回来）。
RX_DATA = 0x14


class Usio(Device):
    name = "usio"
    base = 0x30080000
    size = 0x1000

    def __init__(self) -> None:
        super().__init__()
        self.text = []
        self.raw = bytearray()
        self.dropped = 0
        self.tx_count = 0
        # 【H-USIO-RX-LOOP】0x14 是 DPU 串行口的收发数据寄存器。
        # 实测序列（PC 0x025186FC 一族）：写一字节到 0x14 → 等 0x13 bit2 → 读 0x14 低 8 位。
        # 即「写出去的东西能读回来」的回环。所以 bit2 的语义不是恒定就绪，
        # 而是「有未读走的数据」。写成模型：写 0x14 置位、读 0x14 清位。
        self._rx_pending = False
        self._rx_byte = 0
        self.rx_reads = 0
        self._refresh()

    # 状态字节：0x5D bit2 = 发送就绪（恒 1）；0x13 bit2 = 回环数据未读走。
    # 写在影子内存里，而不是靠读钩子改值——读钩子在值已取出之后才回调，改不回来。
    def _refresh(self) -> None:
        self.mem[STATUS] = 0x04
        # 只动 bit2，其它位保留固件写入的值——0x10..0x13 可能是同一个字的别的字段。
        v = self.mem[STATUS2] & ~0x04
        if self._rx_pending:
            v |= 0x04
        self.mem[STATUS2] = v

    def on_read(self, off: int):
        """读 0x14 = 把回环数据取走，清就绪位。"""
        if RX_DATA <= off < RX_DATA + 2:
            self.rx_reads += 1
            self._rx_pending = False
            self._refresh()
            base = STATUS2 & ~3
            return [(base, bytes(self.mem[base:base + 4]))]
        return None

    def write(self, off: int, value: int, size: int = 4):
        self.accesses += 1
        o = off & ~3
        self.set_word(o, value)
        if TX_DATA <= off < TX_DATA + 2:
            self._emit(value & 0xFF)
        elif RX_DATA <= off < RX_DATA + 2:
            # 回环：写进来的字节成为可读回的数据
            self._rx_byte = value & 0xFFFF
            self._rx_pending = True
        elif size == 1 and 0x00 <= off <= 0x0F:
            self._emit(value & 0xFF)
        self._refresh()
        return [(STATUS & ~3, bytes(self.mem[STATUS & ~3: (STATUS & ~3) + 4])),
                (STATUS2 & ~3, bytes(self.mem[STATUS2 & ~3: (STATUS2 & ~3) + 4]))]

    def _emit(self, ch: int) -> None:
        self.tx_count += 1
        self.raw.append(ch)
        if ch in (0x09, 0x0A, 0x0D) or 0x20 <= ch <= 0x7E:
            self.text.append(chr(ch))
        else:
            self.dropped += 1

    def get_text(self) -> str:
        return "".join(self.text)

    def get_hex(self) -> str:
        return bytes(self.raw[:512]).hex()


def all_devices():
    return [Usio()]
