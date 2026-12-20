
"""外设自动供位（supply）：把「未登记的外设读」填成指定值，让固件继续跑。

来源：_analysis/lv_full.py 里的 onr 钩子。抽出来做成可复用组件，因为
「让某个未知外设返回什么值」是本项目最常用的实验手法之一。

【必须写在最前面的警告】
这是**假硬件**。它填进去的值不代表任何真实器件行为，所以：
  * 用它跑出来的帧缓冲内容、控制流轨迹，**不能**当成固件行为证据；
  * 唯一能当证据的是「固件在这条路径上执行到了哪里」以及「它读了哪些地址」；
  * 定稿的模型必须回到 k3ii/devices/ 里，按实测语义单独实现。

【踩过的坑】
旧脚本填 0xFF，而成像块 51 个等待谓词的语义是「寄存器 bits[1:0]==3 表示忙」，
0xFF & 3 == 3 ⇒ 一旦真走进 0x026C391C（wait_all_idle）就死等 51 圈。
所以默认值改成 0xFFFFFFFC（bits[1:0] = 0）。见 docs §60.2。
"""

from unicorn import UC_HOOK_MEM_READ

# 默认供位值：低两位必须是 0，避开「忙位 == 3」语义。
DEFAULT_VALUE = 0xFFFFFFFC


class Supply:
    """读未登记外设地址时，先把它填成指定值再让固件继续。

    用法：
        with Supply(cpu) as sup:
            cpu.run(...)
        print(sup.addresses)      # 被供过的地址集合
    """

    def __init__(self, cpu, value: int = DEFAULT_VALUE,
                 lo: int = 0x20000000, hi: int = 0x30000000):
        if (value & 0x3) == 0x3:
            raise ValueError(
                "供位值 0x%08X 的低两位是 3，会触发成像块的「忙」语义，"
                "导致 51 连等。请用 0xFFFFFFFC 这类值。" % value)
        self.cpu = cpu
        self.value = value & 0xFFFFFFFF
        self.lo = lo
        self.hi = hi
        self.addresses = set()
        self._hook = None

    def __enter__(self):
        uc = self.cpu.mu
        payload = self.value.to_bytes(4, "little")

        def on_read(uc_, access, address, size, value, user):
            if self.lo <= address < self.hi and address not in self.addresses:
                self.addresses.add(address)
                try:
                    uc_.mem_write(address, payload[:max(1, min(size, 4))])
                except Exception:
                    pass

        self._hook = uc.hook_add(UC_HOOK_MEM_READ, on_read)
        return self

    def __exit__(self, *exc):
        if self._hook is not None:
            self.cpu.mu.hook_del(self._hook)
            self._hook = None
        return False

    def __len__(self):
        return len(self.addresses)
