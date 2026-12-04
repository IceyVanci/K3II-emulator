"""区域路由：把设备接入 Unicorn。

做法（P0 选择 B 方案的落地）：
  1. 设备区域**真实映射**进客户机，内容由设备影子内存提供；
  2. 安装全局写钩子，按地址找到设备并调用其 write()；
  3. 设备若声明「写后需要修正」，登记到 pending，下一条指令前统一应用。

这样读写都走设备影子，Poll 之类「写进去、读回来要变」的语义才能成立。
"""

import collections

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from .device import Device


class Router:
    def __init__(self, uc) -> None:
        self.uc = uc
        self.devices = []
        self.pending = []          # [(addr, bytes)]
        self.writes = 0
        self.log = []                        # (ins, pc, addr, value, size) 设备写历史
        self.log_limit = 4096
        self.reads = collections.Counter()   # 诊断用：谁被读得最多
        # 尾部窗口：停止时用来回答「它到底在读谁、那个值有没有变过」。
        # 存 (addr, value) 而不是只存 addr，因为「值恒定」正是死等的最强证据。
        self.tail = collections.deque(maxlen=512)
        self.image_range = (0, 0)     # 镜像区间：读它是取字面量，不是轮询
        # producerPcs / consumerPcs 的来源（0-D）：每个设备「谁写过 / 谁读过」。
        # 默认关闭——它会给每条访问加一次 reg_read，基线不该为可选功能付这笔钱。
        self.track_sites = False
        self.write_sites = collections.defaultdict(set)
        self.read_sites = collections.defaultdict(set)
        # 需要「谁在执行这条指令」的设备从这里取上下文（当前只有 DPU 的层数据捕获）。
        # 由 Cpu 在构造末尾赋值；不参与快照（save() 只挑上面那几个键），
        # 因为它是一个对象引用，不能也不需要 JSON 化。
        self.cpu = None

    # ---- 装配 -------------------------------------------------------
    def add(self, dev: Device) -> Device:
        for d in self.devices:
            if dev.base < d.base + d.size and d.base < dev.base + dev.size:
                raise ValueError("device %s overlaps %s" % (dev.name, d.name))
        self.uc.mem_map(dev.base, dev.size)
        self.uc.mem_write(dev.base, bytes(dev.mem))
        self.devices.append(dev)
        return dev

    def install(self) -> None:
        self.uc.hook_add(UC_HOOK_MEM_WRITE, self._on_write)
        self.uc.hook_add(UC_HOOK_MEM_READ, self._on_read)

    def _on_read(self, uc, access, address, size, value, user):
        if self.track_sites:
            dev = self.find(address)
            if dev is not None:
                try:
                    self.read_sites[dev.name].add(uc.reg_read(UC_ARM_REG_PC))
                except Exception:
                    pass
        # 注意：UC_HOOK_MEM_READ 的 value 参数对读操作恒为 0，不是「读到的东西」。
        # 想要真正观测到的值必须自己回读内存。这一条踩过一次，代价是
        # 所有地址看起来都「值恒 0、从不变化」，会把正常路径误判成死等。
        self.reads[address] += 1
        try:
            v = int.from_bytes(bytes(uc.mem_read(address, size)), "little")
        except Exception:
            v = -1
        self.tail.append((address, v))
        # 读副作用（如「读一次就清就绪位」）。与写一样走延迟修正，
        # 因为本回调所在的时刻内存访问还没完全结束。
        dev2 = self.find(address)
        if dev2 is not None:
            hook = getattr(dev2, "on_read", None)
            if hook is not None:
                off2 = address - dev2.base
                fix2 = hook(off2)
                if fix2:
                    for foff, data in fix2:
                        self.pending.append((dev2.base + foff, data))

    # ---- 分派 -------------------------------------------------------
    def find(self, addr: int):
        for d in self.devices:
            if d.base <= addr < d.base + d.size:
                return d
        return None

    def _on_write(self, uc, access, address, size, value, user):
        dev = self.find(address)
        if dev is None:
            return
        self.writes += 1
        # 只有声明了 trace_write 的设备才需要 pc/ins（当前只有 DPU），
        # 其它设备的行为与以前逐字节一致。
        trace = getattr(dev, "trace_write", None)
        pc = None
        if trace is not None or self.track_sites or len(self.log) < self.log_limit:
            try:
                pc = uc.reg_read(UC_ARM_REG_PC)
            except Exception:
                pc = 0
        if self.track_sites:
            self.write_sites[dev.name].add(pc)
        if len(self.log) < self.log_limit:
            self.log.append((pc, address, value if value is not None else 0, size))
        off = address - dev.base
        if trace is not None:
            # 在存储生效之前记录：记的是「这一条存储事务」本身（设备怎么解释由设备决定）
            trace(off, value if value is not None else 0, size, pc,
                  self.cpu.ins if self.cpu is not None else -1)
        fix = dev.write(off, value if value is not None else 0, size)
        # 普通存储：把设备影子同步回客户机（保证读到的就是设备状态）
        self.pending.append((address, bytes(dev.mem[(off & ~3):(off & ~3) + 4])))
        if fix:
            for foff, data in fix:
                self.pending.append((dev.base + foff, data))

    def flush(self) -> None:
        """在下一条指令前应用所有延迟修正。"""
        if not self.pending:
            return
        for addr, data in self.pending:
            try:
                self.uc.mem_write(addr, data)
            except Exception:
                pass
        self.pending.clear()

    def hot_reads(self, n: int = 10):
        return [("0x%08X" % a, c) for a, c in self.reads.most_common(n)]

    def tail_reads(self, n: int = 6):
        """尾部窗口里最热的读地址，附带观察到的不同取值数。"""
        counts = collections.Counter()
        vals = collections.defaultdict(set)
        for addr, value in self.tail:
            counts[addr] += 1
            vals[addr].add(value)
        lo, hi = self.image_range
        out = []
        for addr, c in counts.most_common(n):
            dev = self.find(addr)
            if dev is not None:
                where = dev.name
            elif lo <= addr < hi:
                where = "image"      # 取字面量/常量表，天生恒定，不是轮询
            else:
                where = "ram"
            out.append({
                "addr": "0x%08X" % addr,
                "n": c,
                "distinct_values": len(vals[addr]),
                "values": ["0x%08X" % v for v in sorted(vals[addr])[:6]],
                "device": where,
                "is_poll_candidate": where != "image",
            })
        return out

    def snapshot(self) -> dict:
        return {d.name: {"base": "0x%08X" % d.base, "accesses": d.accesses,
                         "words": {"+0x%03X" % o: "0x%08X" % d.word(o)
                                   for o in range(0, d.size, 4) if d.word(o)}}
                for d in self.devices}
