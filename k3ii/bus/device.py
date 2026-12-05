"""设备基类。

设计要点（来自实测）：
  Unicorn 的 UC_HOOK_MEM_WRITE 在存储**生效之前**回调，所以「写入即被消费」这类语义
  （例如 0xF8100604 写完要立刻读回 0）不能在写钩子里直接 mem_write —— 会被随后的
  真实存储覆盖（探针里踩过）。这里用「延迟修正」：写钩子登记修正，下一条指令前统一应用。
"""


class Device:
    name = "device"
    base = 0
    size = 0

    def __init__(self) -> None:
        self.mem = bytearray(self.size)
        self.accesses = 0

    # ---- 影子内存 ---------------------------------------------------
    def word(self, off: int) -> int:
        return int.from_bytes(self.mem[off:off + 4], "little")

    def set_word(self, off: int, value: int) -> None:
        self.mem[off:off + 4] = (value & 0xFFFFFFFF).to_bytes(4, "little")

    # ---- 访问入口 ---------------------------------------------------
    def read(self, off: int) -> int:
        """默认行为：返回影子内存。子类可覆盖特殊偏移。"""
        self.accesses += 1
        return self.word(off & ~3)

    def write(self, off: int, value: int, size: int = 4):
        """默认行为：写入影子内存。子类可覆盖。

        返回需要「延迟修正」的 (off, bytes) 列表；默认无。
        """
        self.accesses += 1
        self.set_word(off & ~3, value)
        return None

    def refresh(self):
        """把「硬件常数」重新落回影子内存；默认什么都不做。

        为什么需要这个钩子：快照恢复用 setattr 覆盖 self.mem，会把构造时写进去的
        常数冲掉；而客户机的读走的是 unicorn 映射页（直读影子），不是本类的 read()，
        所以常数必须真的落在 mem 里，且每次恢复后重新落一遍。
        """
        return None

    def on_read(self, off: int):
        """读之后的副作用（对应 GFX 的 sideEffects.readClear）。

        为什么叫 on_read 而不是 read：Unicorn 的读钩子在**值已经取出之后**才回调，
        改不回来这次读到的值；能改的只有「下一次读」会看到的内容。
        所以这里表达的是「读一次就把状态清掉」这类语义，修正由 Router 延迟应用。

        返回 [(off, bytes)] 列表；默认无副作用。
        """
        return None
