
"""LVDS 显示接口区块模型（0x20000000-0x2002FFFF）。

【命名更正 2026-12-01 05:40】
本区块此前被本项目叫作「成像前端（imaging front end）」，**这个名字是错的**。
在镜像里直接搜字符串得到的实证是：

    CProLvdsUnit              @0x024C6160
    CProRasterBufferUnit      @0x024C4FEC
    CProOffsetAfterElfUnit    @0x024C5341
    IO_PRO.LVDS.LVDSTRG...    @0x0266649A
    IO_B2Y / CColorProcessDriver  @0x02551DB2 / 0x02551DD8
    "CImaging"                **镜像里不存在**

所以 0x20000000 是 **IO_PRO —— LVDS 显示驱动接口**（LVDS 接口在 base+0x100..0x170，
光栅缓冲在 base+0x200..0x214，色彩处理 IO_B2Y 在 0x20022000）。
它与「图像传感器」无关；按纪律「不许从位置猜名字，要看它自己怎么说」，此处改名。

【保留的实测事实（与命名无关，仍然有效）】
- 662 个寄存器、381 个访问器函数组（_analysis/recon_imaging_frontend.md，文件名待改）
- 51 个等待谓词语义统一，反汇编为：
      ldr r0,[r0] ; ldr r0,[r0] ; and r0,r0,#3 ; cmp r0,#3
      moveq r0,#1 ; movne r0,#0 ; bx lr
  即 **寄存器 bits[1:0] == 3 表示「忙」**。
- 门铃寄存器 0x20000100：0x024C5388 写 1 启动、0x024C53A0 写 0 停止。
- 通道步长 0x80；0x20001C00 与 0x20001D00 是两份完全相同的 A/B 通道。

【建模假设 H-LVDS-INSTANT】
把「启动一次操作」视为瞬时完成：寄存器写入后若 bits[1:0]==3，
下一次读到的是 0（已完成）而不是 3（仍忙）。只动 bits[1:0]，其余位原样保留。

【未知（必须保持登记）】
1. bits[1:0] 的其它取值（0/1/2）确切含义未验证；
2. 真实完成延迟未知；
3. 光栅数据本体（像素来源）完全没有建模——本模型只解决「忙位」，不产生图像内容；
4. 12 组纯只读状态寄存器的复位值未知；
5. 0x20005010 那组（and #0x111，5 路）的选通语义未知；
6. LVDS 接口段 base+0x100..0x170 的字段含义未逐一验证。
"""

from .shadow import ShadowDevice

BUSY_MASK = 0x3
BUSY_DONE = 0x0


class LvdsUnit(ShadowDevice):
    """IO_PRO（LVDS 显示接口）最小模型：真影子读写 + 忙位瞬时完成。"""

    name = "lvds"
    base = 0x20000000
    size = 0x30000

    def __init__(self, name=None, base=None, size=None) -> None:
        super().__init__(name or self.name, base or self.base, size or self.size)
        self.busy_cleared = 0

    def read(self, off: int) -> int:
        value = super().read(off)
        if (value & BUSY_MASK) == BUSY_MASK:
            self.busy_cleared += 1
            done = value & ~BUSY_MASK
            self.set_word(off & ~3, done)
            return done
        return value


def all_devices():
    return [LvdsUnit()]
