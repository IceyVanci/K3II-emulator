"""大块 RAM：匿名 mmap 惰性背板。

为什么需要它：
  固件的堆从 0x40000000 起长，实测第 108,376 条指令处写到 0x409F23F0，
  已经超过原先 8 MiB 的手工上限。DRAM 的真实容量我们无法从镜像直接读出，
  （注：镜像里有 901 处 0x40000000 字面量，基本都不是容量常量。）
  用 mem_map + 全零 buffer 会真的分配并清零整块内存，
  512 MiB 就要 512 MiB 常驻；换成匿名 mmap + mem_map_ptr 之后，
  只有被真正写到的页才会变成物理页，映射开销是 O(1)。

实测约束（probe_mmap*.py）：
  Uc.mem_map_ptr 不能直接吃 mmap 对象，必须传 ctypes 取到的地址；
  且 backing 对象与 ctypes 数组都必须保持存活，否则是悬垂指针。
"""

import ctypes
import mmap

from unicorn import UC_PROT_ALL


class LazyRam:
    """按需提交的 RAM 区域。读未写过的地址恒为 0，与真实 RAM 上电语义一致。"""

    def __init__(self, name: str, base: int, size: int) -> None:
        self.name = name
        self.base = base
        self.size = size
        self._buf = mmap.mmap(-1, size)
        self._arr = (ctypes.c_char * size).from_buffer(self._buf)
        self._ptr = ctypes.addressof(self._arr)

    def map_into(self, uc) -> None:
        uc.mem_map_ptr(self.base, self.size, UC_PROT_ALL, self._ptr)

    def contains(self, addr: int) -> bool:
        return self.base <= addr < self.base + self.size

    def read_u32(self, addr: int) -> int:
        off = addr - self.base
        return int.from_bytes(self._buf[off:off + 4], "little")

    def defrag_note(self) -> dict:
        return {"name": self.name, "base": "0x%08X" % self.base,
                "size": "0x%08X" % self.size}
