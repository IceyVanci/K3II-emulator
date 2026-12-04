"""地址空间与区域表。

约定：区域互不重叠，未覆盖的地址一律视为 UNMAPPED。
P0 阶段只登记「已知位置」——镜像自身与 SRAM；其余全部留空，交给日记记录。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Region:
    name: str
    base: int
    size: int

    @property
    def end(self) -> int:
        return self.base + self.size

    def contains(self, addr: int) -> bool:
        return self.base <= addr < self.end


class AddressSpace:
    def __init__(self) -> None:
        self._regions: list = []

    def add(self, name: str, base: int, size: int) -> Region:
        for r in self._regions:
            if base < r.end and r.base < base + size:
                raise ValueError("region %s overlaps %s" % (name, r.name))
        reg = Region(name, base, size)
        self._regions.append(reg)
        return reg

    def find(self, addr: int):
        for r in self._regions:
            if r.contains(addr):
                return r
        return None

    def regions(self):
        return list(self._regions)
