"""通用影子设备：只做存储，不建模状态机。

用途：先把「必须不 fault」的块接上，让固件继续往前走，再把真正有语义的偏移
逐个升级成专门设备。这是 Discovery 循环里最省事的台阶。

每个设备的偏移清单都来自实测（_analysis/R2-gpio-clock.md、T3-clkblock.md、
PENTAX-K3II-计划-v0.3.md §5 的首触时间线），不是猜的。

【profiles · 2026-11-29 新增，来自 GFX 的 catalog/devices/soc-panel.yaml】
同一块地址经常同时存在几套互斥假设。过去我们是"改代码 -> 跑 -> 再改"，历史假设直接丢掉；
现在把每套假设写成具名 profile，用参数切换，可以一次跑完再比较。

profile 的形态：
    {"off":   {"force": {}, "self_clear": {}, "const": {}}," :  ...}
可选键：const（初始化就写进影子内存的值）、force（写入时强制置位）、
self_clear（写入时强制清位）。未给出的键沿用设备的基础配置。
"""

from ..bus.device import Device


class ShadowDevice(Device):
    """纯影子设备。可选 force / self_clear / const，以及具名 profiles。

    force 的用途只有一种：固件对某个状态位做**无超时轮询**（等它变 1），
    而这一步的语义必然由硬件保证。把它写进数据里而不是代码里，
    并且每条都要在 board json 的 evidence 里说清是哪条指令在等它。
    """

    def __init__(self, name: str, base: int, size: int = 0x1000,
                 force: dict = None, self_clear: dict = None,
                 const: dict = None, profiles: dict = None,
                 profile: str = None) -> None:
        self.name = name
        self.base = base
        self.size = size
        self._base_force = dict(force or {})
        self._base_self_clear = dict(self_clear or {})
        self._base_const = dict(const or {})
        self.profiles = {k: dict(v) for k, v in (profiles or {}).items()}
        if profile is None and self.profiles:
            profile = sorted(self.profiles)[0]
        if profile is not None and profile not in self.profiles:
            raise ValueError("设备 %s 没有名为 %r 的 profile（可选：%s）"
                             % (name, profile, sorted(self.profiles)))
        self.profile = profile
        self._resolve()
        super().__init__()
        for off, val in self.const.items():
            self.set_word(off, val)
        for off, val in self.force.items():
            self.set_word(off, val)

    def _resolve(self) -> None:
        """把基础配置与选中 profile 的覆盖合并成最终生效的三张表。

        注意是**整体替换**而不是逐键合并：profile 里写了 force:{} 就表示"这套假设下
        没有任何强制置位"，而不是"沿用基础配置"。逐键合并没法表达"去掉一条 force"，
        而那恰恰是假设对比里最常见的情况。
        """
        ov = self.profiles.get(self.profile, {}) if self.profile else {}
        self.const = dict(ov["const"] if "const" in ov else self._base_const)
        self.force = dict(ov["force"] if "force" in ov else self._base_force)
        self.self_clear = dict(
            ov["self_clear"] if "self_clear" in ov else self._base_self_clear)

    def set_profile(self, name: str) -> None:
        "切换假设。必须在 run 之前调用：const 只在初始化时写进影子内存。"
        if name not in self.profiles:
            raise ValueError("设备 %s 没有名为 %r 的 profile（可选：%s）"
                             % (self.name, name, sorted(self.profiles)))
        self.profile = name
        self._resolve()
        for off, val in self.const.items():
            self.set_word(off, val)
        for off, val in self.force.items():
            self.set_word(off, val)

    def write(self, off: int, value: int, size: int = 4):
        o = off & ~3
        self.accesses += 1
        w = value
        if o in self.const:
            w = self.const[o]
        if o in self.force:
            w = w | self.force[o]
        if o in self.self_clear:
            w &= ~self.self_clear[o]
        self.set_word(o, w)
        if o in self.const or o in self.force or o in self.self_clear:
            return [(o, self.mem[o:o + 4])]
        return None


# 首次接触时间线里出现的块（见计划 v0.3 §5）
#   0xD0001000  引脚复用/焊盘配置（14 个偏移，含读回）
#   0xD0002000  GPIO（25 个偏移，11 处读后写）
#   0xD0000000  另有 8 个引用点
#   0xFFF64000  只写（+0x00 32 次、+0x20 6 次）→ 可先做成哑寄存器
_FACTORY = [
    ("pinmux", 0xD0001000),
    ("gpio", 0xD0002000),
    ("sysctl", 0xD0000000),
    ("padcfg", 0xFFF64000),
    ("sys0", 0xF8000000),        # 首触 #3572，全镜像 362 次字面量
    ("sys1", 0xCF000000),        # 首触 #3575
    ("ddrreg", 0x20040000),      # 首触 #3578
    # A9 私有外设/SCU 区（GFX 项目的同族 SoC 把 PERIPHBASE 放在 0xFFFF0000）
    ("mpcore", 0xFFFF0000, 0x10000),   # 首触 #91638 读 0xFFFFA040
    ("blk3001", 0x30012000),
]


def all_devices():
    out = []
    for item in _FACTORY:
        name, base = item[0], item[1]
        size = item[2] if len(item) > 2 else 0x1000
        out.append(ShadowDevice(name, base, size))
    return out
