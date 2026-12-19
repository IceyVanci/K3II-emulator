
"""按键硬件：给固件补上「开关矩阵读取」与「GPIO 电平」，并驱动真实的折叠代码。

【本模块回答的问题】
固件里按键链路分两段：
    A. 采样（C-Core 的 CMatrixSwitchService）
           0x0209C02C poll -> 0x0209BFE8 sample(group)
           0x0209BFE8 里唯一的硬件读取点 = bl 0x010026D8(基址, 0)
    B. 折叠（C-Core 的 CSwitchService）
           0x0209C720(obj, mode) -> 13 字节状态；mode 2/3 是「只更新一位」的快路径

0x010026D8 位于 0x01000000 段（镜像里没有这一段），所以真实启动里采样跑不到。
本模块在模拟器里补三个东西，**都不改固件镜像**：
    1) 0x010026D8 的桩：按组返回位图（组号由调用方 sample(group) 给出）；
    2) 0x30010000 起始的 GPIO 数据页（仿真影子内存），键位电平就落在这里；
    3) 资源对象工厂：构造固件认的 {+0x10 数据寄存器地址, +0x24 掩码}。

【固件侧读 GPIO 的方式（实测，0x0202C88C）】
    r1 = [resobj+0x10]   ; 数据寄存器地址
    r1 = [r1]            ; 读该地址
    r0 = [resobj+0x24]   ; 掩码
    tst r0, r1
    moveq r0, #1         ; 位为 0 -> 返回 1
    movne r0, #0         ; 位为 1 -> 返回 0
所以 0x0209CC68 的语义是 status[5].bit4 = (电平位)。电平 1 -> bit4 = 1。

【已验证（本轮实测）】
    * 0x0209CC2C = ldr r0,[r4,#0x80]（mode 2 入口），0x0209CC68 同（mode 3 入口）
    * mode 3 收尾把结果 strb 到 [[this+0x80]+5]，位置 0x0209CC4C；
      紧接着 0x0209CC50 会向资源 0x13A 发送 13 字节，因此探针在 0x0209CC50 前停。
    * 资源 id 与状态位的对应（取自 0x0209CA18 起的 mode 0 组装）：
        byte5.bit0 = 0xA0(AF)  bit1 = 0xA1(S2)  bit4 = 0x42(S1)
        bit5 = 0x8F           bit6 = 0x90       bit7 = 0x91
    * 资源描述符布局（构造器 0x02028B44 实测）：
        desc+0x00 -> obj+0x10 数据寄存器地址
        desc+0x14 -> obj+0x24 掩码
        desc+0x1C -> obj+0x2C 资源 id
      镜像里只找到两处这样的描述符（id 0x106/0x107，地址 0x30010434），
      按键用的描述符由 C-Core 运行期构建 —— 故这里必须**显式绑定**，不许猜。

【边界】
    * 只映射 0x01000000 起的一页和 0x30010000 起的一页，其余字节不动；
    * 不进板级设备表，因此严格基线的 37 个设备 / 已映射区不变；
    * bind_resource 的地址与掩码是**外部输入**，不是从固件读出来的（固件那些值
      要等 C-Core 跑起来才存在）。没绑定 = 掩码 0 = 电平恒 0。
"""

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6,
                               UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
                               UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12,
                               UC_ARM_REG_SP, UC_ARM_REG_PC)

# v34.2：直调探针（_invoke）会改 R0–R3/LR 等；以前只还原 PC/SP/CPSR，
# 在固件正执行任意代码时调用 sample() 后，这些被改的寄存器会让下一次 auto run 跳到无效 PC
# （实测 3 次 auto run 后 sample → 下次 run PC=0x40A01804 Invalid instruction）。
# 探针作为“无副作用采样”必须把通用寄存器也原样还原。
_CALL_SAVE_REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                   UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
                   UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                   UC_ARM_REG_R12, UC_ARM_REG_LR)

MISSING_SEGMENT = 0x01000000
MISSING_SIZE = 0x30000
STUB_ENTRY = 0x010026D8
SAMPLE_FN = 0x0209BFE8
POLL_FN = 0x0209C02C
SELECT_FN = 0x0209BE68
GROUP_COUNT = 3

# 折叠（CSwitchService）：两个「只更新一位」的快路径入口
COLLAPSE_MODE2 = 0x0209CC2C      # 资源 0x91 -> 状态 byte5.bit7
COLLAPSE_MODE3 = 0x0209CC68      # 资源 0x42 -> 状态 byte5.bit4
COLLAPSE_COMMIT = 0x0209CC4C     # strb r0,[r1,#5]
COLLAPSE_SEND = 0x0209CC50       # 之后就要发 13 字节，探针在这里停

STATUS_LEN = 0x0D

# 状态字节 / 位：资源 id -> (字节, 位)
BIT_AF = (0xA0, 5, 0)
BIT_S2 = (0xA1, 5, 1)
BIT_S1 = (0x42, 5, 4)
BIT_8F = (0x8F, 5, 5)
BIT_90 = (0x90, 5, 6)
BIT_91 = (0x91, 5, 7)

# GPIO 数据页：**实测**（见下）。板级表里本来就有 name="gpio" 的 shadow 设备在 0xD0002000，
# 所以这里不新建设备，只往它的影子里写电平。
GPIO_BASE = 0xD0002000
GPIO_SIZE = 0x1000
GPIO_DEFAULT = GPIO_BASE + 0x00C          # 0xD000200C = S1 那一组所在的寄存器
GPU_DEVICE_BASE = GPIO_BASE               # 板级设备覆盖的区间（与 GPIO 页同一块）
GPU_DEVICE_SIZE = GPIO_SIZE

# 【实测·2026-12-04】C-Core 跑到 22 万条时，它的硬件资源登记表 0x40006944 里已经有 264 项；
# 直接读出「资源 id -> (数据寄存器地址, 掩码)」。按键那 10 个如下：
#   id  数据寄存器    掩码   通道
KEY_RESOURCES = {
    0x31: (0xD0002004, 0x08),   # 矩阵 组0 选通（写 0 = 选中）
    0x32: (0xD0002004, 0x10),   # 矩阵 组1 选通
    0x33: (0xD0002004, 0x20),   # 矩阵 组2 选通
    0x42: (0xD000200C, 0x10),   # S1 半按   -> 状态 byte5.bit4
    0x8F: (0xD0002044, 0x20),   #           -> 状态 byte5.bit5
    0x90: (0xD0002044, 0x40),   #           -> 状态 byte5.bit6
    0x91: (0xD0002044, 0x80),   #           -> 状态 byte5.bit7
    0xA0: (0xD0002054, 0x01),   # AF 按钮   -> 状态 byte5.bit0
    0xA1: (0xD0002054, 0x02),   # S2 全按   -> 状态 byte5.bit1
}
# 注意：不能从 id 线性外推。0x26..0x37 确实是 0x26 + 8*port + bit 的连续排法，
# 但 0x8F/0x90/0x91 落在 0xD0002044、0xA0/0xA1 落在 0xD0002054 —— 与线性预测不符。
# 这就是为什么必须实测（_analysis/b6_registry.py）。

# ---- 具名按键 ---------------------------------------------------------
# 这一层只做一件事：把「人嘴里的键名」映射到上面那张**实测**表里的资源 id。
# 名字的出处：
#   AF / S2 / S1 是机身刻字，也是固件状态位 byte5 的 bit0/bit1/bit4（见 BIT_* 常量）；
#   **2026-12-16 补**（`_analysis/m44_keys_real_display.md`）：固件开关表 0x020BE3F0 + CSwitchTestMode：
#     AF=0x1C(AF)、S2=0x1D(SWR)、S1=0x1E(SWS)、**0x8F→0x1F(DISP)**、**0x90→0x20(MENU)**；
#     0x91→0x21 在 CSwitchTestMode 里**没有打印名字** → 仍叫 KEY91，不编。
#   内部键名（AF/S1/S2/KEY8F/KEY90/KEY91）保持不变；界面显示标签见 k3ii/ui/keylabels.py。
# 极性固定为「低电平 = 按下」：按下时把对应位清 0。set_resource(rid, True) 是置位，
# 所以 press() 内部传的是 not pressed —— 这一点很容易写反，测试里专门钉住了。
KEYS = {
    "AF":     0xA0,
    "S2":     0xA1,
    "S1":     0x42,
    "KEY8F":  0x8F,
    "KEY90":  0x90,
    "KEY91":  0x91,
}

# ---- 24 位矩阵的按键：四向键 + 中键（m46）+ LIVE（m50）-------------------------
# 名字来自固件自己的 CSwitchTestMode 打印名（_analysis/d_keysemantics.md §3）：
#   id 0x00=4WOK、0x01=4WL、0x02=4WR、0x03=4WU、0x04=4WD（全在 group0，位 0..4）。
# 组/位是固件开关表 0x020BE3F0 的实测（§2.1）；这些是**矩阵位**（id），不是资源 id。
# 【推断】4WU/4WD/4WL/4WR ↔ 真机四向键的 上/下/左/右：固件名自带 U/D/L/R；手册 p.11 只给
# 四向键 (ABCD) 总称与「move the cursor」。物理行列仍未解（d_keysemantics §5）。
# LIVE：group0 位7 = 开关 ID 0x06，CSwitchTestMode 名 LIVE（手册的 Live View/REC button (K) 对应它
# 是推断；这里只当 --realscreen 的宿主演示入口，不宣称等于真机 K 键）。
MATRIX_KEYS = {
    "4WOK": (0, 0),
    "4WL": (0, 1),
    "4WR": (0, 2),
    "4WU": (0, 3),
    "4WD": (0, 4),
    "LIVE": (0, 7),
}

# 24 位开关矩阵（三组 × 8 位）。上面 MATRIX_KEYS 只是其中 5 个有固件名字的导航位；
# 其余位对应哪个物理键（机身行列位置），固件镜像里没有给出 —— 这里只暴露「可寻址」，不编。
# 组选通由 0xD0002004 的 bit3/4/5 决定（低有效）。
MATRIX_GROUPS = GROUP_COUNT
MATRIX_BITS = MATRIX_GROUPS * 8

SCRATCH = 0x0F000000
OBJ = SCRATCH + 0x2000
STATUS = OBJ + 0x800             # 13 字节状态缓冲
RES_POOL = OBJ + 0x400           # 资源对象池
RES_STRIDE = 0x40
RES_SLOTS = 16
RES_ADDR = 0x10                  # 数据寄存器地址
RES_MASK = 0x24                  # 掩码
STACK_TOP = SCRATCH + 0x07F0
RETURN = SCRATCH + 0x0FF0

_LDR_R0_PC0 = 0xE59F0000
_BX_LR = 0xE12FFF1E


class KeyPad:
    """补上开关矩阵读取点与 GPIO 电平，并可用真实固件代码折叠状态。"""

    def __init__(self, cpu) -> None:
        self.cpu = cpu
        self.uc = cpu.mu
        self.group_masks = [0] * GROUP_COUNT
        self._slots = {}
        self._ensure()
        self._build_object()
        self.set_buttons(0)

    # ---- 内存 -------------------------------------------------------
    def _ensure(self) -> None:
        uc = self.uc
        for base, size in ((SCRATCH, 0x10000), (MISSING_SEGMENT, MISSING_SIZE),
                           (GPIO_BASE, GPIO_SIZE)):
            try:
                uc.mem_read(base, 4)
            except Exception:
                uc.mem_map(base, size)
        uc.mem_write(RETURN, (0xEAFFFFFE).to_bytes(4, "little"))
        uc.mem_write(OBJ, b"\x00" * 0x900)

    def _build_object(self) -> None:
        """造一个 CSwitchService 形状的对象：只要 mode 2/3 快路径需要的字段。

        +0x18 资源 0x42(S1)  +0x1C 资源 0xA1(S2)  +0x20 资源 0x91
        +0x38 资源 0xA0(AF)  +0x80 状态缓冲指针  +0xA0 资源 0x13A(发送目标)
        """
        for rid in (BIT_S1[0], BIT_S2[0], BIT_91[0], BIT_AF[0], 0x13A):
            self.resource(rid)
        w = lambda off, val: self.uc.mem_write(OBJ + off, (val & 0xFFFFFFFF).to_bytes(4, "little"))
        w(0x18, self.resource(BIT_S1[0]))
        w(0x1C, self.resource(BIT_S2[0]))
        w(0x20, self.resource(BIT_91[0]))
        w(0x38, self.resource(BIT_AF[0]))
        w(0x80, STATUS)
        w(0xA0, self.resource(0x13A))
        self.clear_status()

    # ---- 资源对象 ---------------------------------------------------
    def resource(self, rid: int) -> int:
        """资源 id -> 资源对象地址（惰性分配，地址稳定）。未绑定时掩码 0。"""
        if rid in self._slots:
            return self._slots[rid]
        if len(self._slots) >= RES_SLOTS:
            raise RuntimeError("资源槽用完（%d 个）：%r" % (RES_SLOTS, sorted(self._slots)))
        addr = RES_POOL + len(self._slots) * RES_STRIDE
        self.uc.mem_write(addr, b"\x00" * RES_STRIDE)
        # 有实测值的直接按实测绑；没有的留「地址默认、掩码 0」（= 恒定读出 0）
        gpio_addr, mask = KEY_RESOURCES.get(rid, (GPIO_DEFAULT, 0))
        self._put32(addr + RES_ADDR, gpio_addr)
        self._put32(addr + RES_MASK, mask)
        self._slots[rid] = addr
        return addr

    def bind_resource(self, rid: int, addr: int, mask: int) -> int:
        """把资源 id 绑到「某地址的某几位」。返回资源对象地址。

        这是**外部输入**：真实值要等 C-Core 把它的资源表建起来才知道，这里不许猜。
        """
        if not (GPIO_BASE <= addr < GPIO_BASE + GPIO_SIZE):
            raise ValueError("数据地址不在 GPIO 页内: 0x%08X" % addr)
        obj = self.resource(rid)
        self._put32(obj + RES_ADDR, addr)
        self._put32(obj + RES_MASK, mask & 0xFFFFFFFF)
        return obj

    # ---- GPIO 电平 --------------------------------------------------
    def set_level(self, addr: int, mask: int, level) -> None:
        """设置数据寄存器里的若干位。level 为真则置位，否则清零。

        写时必须同时更新**板级设备影子**与 Unicorn 的映射内存：Router 的分派用
        dev.mem 做权威，而固件读的是 Unicorn 映射。只改一边会让两边不一致。
        """
        if not (GPIO_BASE <= addr < GPIO_BASE + GPIO_SIZE):
            raise ValueError("地址不在 GPIO 页内: 0x%08X" % addr)
        addr &= ~3
        cur = self._get32(addr)
        value = (cur | mask) if level else (cur & ~mask & 0xFFFFFFFF)
        self._put32(addr, value)

    def level(self, addr: int, mask: int) -> int:
        return 1 if (self._get32(addr & ~3) & mask) else 0

    def set_resource(self, rid: int, level) -> None:
        """按已绑定的地址/掩码直接设电平。"""
        obj = self.resource(rid)
        self.set_level(self._get32(obj + RES_ADDR), self._get32(obj + RES_MASK), level)

    # ---- 具名按键（给宿主/命令行用的那一层） --------------------------
    def press(self, name: str, pressed: bool = True) -> None:
        """按下一个具名按键。名字取自 KEYS。

        极性：固件是「低电平 = 按下」，所以按下时把对应 GPIO 位**清 0**。
        """
        rid = KEYS.get(name)
        if rid is None:
            raise KeyError("未知按键 %r；可用 %s" % (name, sorted(KEYS)))
        self.set_resource(rid, not pressed)

    def pressed(self, name: str) -> int:
        """读回某个具名按键的「按下」状态（1 = 按下）。"""
        rid = KEYS.get(name)
        if rid is None:
            raise KeyError("未知按键 %r；可用 %s" % (name, sorted(KEYS)))
        obj = self.resource(rid)
        return 0 if self.level(self._get32(obj + RES_ADDR), self._get32(obj + RES_MASK)) else 1

    def release_all(self) -> None:
        """把所有具名按键置为松开（电平拉高）。"""
        for rid in KEYS.values():
            self.set_resource(rid, True)

    # ---- 采样（矩阵位图） -------------------------------------------
    def set_buttons(self, mask: int, group: int = None) -> None:
        """设置矩阵位图。group=None 表示三组同时设（兼容旧行为）。"""
        mask &= 0xFF
        if group is None:
            self.group_masks = [mask] * GROUP_COUNT
        else:
            if not (0 <= group < GROUP_COUNT):
                raise ValueError("组号越界: %r" % (group,))
            self.group_masks[group] = mask
        self._write_stub(self.group_masks[0])

    def _write_stub(self, mask: int) -> None:
        self.uc.mem_write(STUB_ENTRY, _LDR_R0_PC0.to_bytes(4, "little"))
        self.uc.mem_write(STUB_ENTRY + 4, _BX_LR.to_bytes(4, "little"))
        self.uc.mem_write(STUB_ENTRY + 8, (mask & 0xFF).to_bytes(4, "little"))

    def _call(self, entry, args, limit=200_000, r4=None) -> bool:
        return self._invoke(entry, args, limit=limit, r4=r4)

    def _invoke(self, entry, args=(), limit=200_000, r4=None, stop_pcs=()) -> dict:
        """在客户机里跑一段固件代码，返回 {ok, stop_at}。

        ok = 走到了 RETURN；stop_at = 命中的停点（如果给了 stop_pcs）。
        """
        uc, cpu = self.uc, self.cpu
        out = {"ok": False, "stop_at": None}

        def hook(uc_, address, size, user):
            if address in stop_pcs:
                out["stop_at"] = address
                uc_.emu_stop()
            elif address == RETURN:
                out["ok"] = True
                uc_.emu_stop()

        h = uc.hook_add(4, hook)
        pc0 = uc.reg_read(UC_ARM_REG_PC)
        cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
        sp0 = uc.reg_read(UC_ARM_REG_SP)
        # 保存/恢复：这个探针曾经把 timer_enable/irq_period/max_ins 改完不还原，
        # 导致后续在同一 Cpu 上做别的实验（例如显示上电）时定时器是关的、pump 永不到达。
        saved = {
            "timer_enable": cpu.timer_enable,
            "irq_period": getattr(cpu, "irq_period", 0),
            "max_ins": getattr(cpu, "max_ins", None),
        }
        pc_here = uc.reg_read(UC_ARM_REG_PC)
        saved_regs = {r: uc.reg_read(r) for r in _CALL_SAVE_REGS}
        # v34.2 reviewer 收尾：探针期间会清 pending IRQ/WFI 状态与 stop_reason，但这些是调用者现场；
        # 如果探针恰好落在已锁存 timer IRQ 时，不还原就会丢一拍（下次 tick 才重发）。保存→探测期清空→finally 还原。
        saved_sched = {n: getattr(cpu, n, None) for n in
                       ("_pending_irq", "_irq_due", "_due_irq", "_wfi_resume", "_cpsr_pending", "_stop_reason")}
        cpu._pending_irq = None
        cpu._irq_due = False
        cpu._due_irq = None
        cpu._wfi_resume = None
        cpu.timer_enable = False
        cpu.irq_period = 0
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0 | 0x80)
        uc.reg_write(UC_ARM_REG_LR, RETURN)
        uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
        if r4 is not None:
            uc.reg_write(UC_ARM_REG_R4, r4)
        for i, a in enumerate(args[:4]):
            uc.reg_write([UC_ARM_REG_R0, UC_ARM_REG_R1,
                          UC_ARM_REG_R2, UC_ARM_REG_R3][i], a)
        cpu.max_ins = cpu.ins + limit
        cpu._stop_reason = ""
        try:
            cpu.run(entry=entry, max_ins=cpu.max_ins)
        except Exception:
            pass
        finally:
            uc.hook_del(h)
            uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
            uc.reg_write(UC_ARM_REG_SP, sp0 or 0x409F7FF8)
            cpu.timer_enable = saved["timer_enable"]
            cpu.irq_period = saved["irq_period"]
            if saved["max_ins"] is not None:
                cpu.max_ins = saved["max_ins"]
            # PC 也要还原：探针是停在 RETURN（`b .` 自循环）上的，不还原 PC 的话
            # 之后任何继续执行都会在这些死循环里空转（实测把显示上电卡成 pump-not-reached）。
            uc.reg_write(UC_ARM_REG_PC, pc_here)
            # v34.2：通用寄存器也还原（探针的 R0–R3/LR 曾是调用者的现场）；
            # 否则在固件任意执行点上 sample() 后，下一次自动 run 会撞无效 PC。
            for _r, _v in saved_regs.items():
                uc.reg_write(_r, _v)
            # 还原探针前已锁存的 IRQ/WFI/CPSR/stop_reason 现场（探针期间它们被清空以隔离定时器）。
            for _n, _v in saved_sched.items():
                setattr(cpu, _n, _v)
        return out

    def _prime(self, group: int) -> None:
        self.uc.mem_write(OBJ + 8, bytes([group & 0xFF]))
        self.uc.mem_write(OBJ + 0x24, (0x40B00000).to_bytes(4, "little"))

    def sample(self, group: int = 0) -> dict:
        """按某一组采样。硬件返回该组的位图（模拟器代行组选通的职责）。"""
        if not (0 <= group < GROUP_COUNT):
            raise ValueError("组号越界: %r" % (group,))
        self._write_stub(self.group_masks[group])
        self._prime(group)
        ok = self._call(SAMPLE_FN, [OBJ, group])["ok"]
        base = OBJ + group
        vals = {}
        for name, off in (("current", 0x09), ("release", 0x0C),
                          ("press", 0x0F), ("change", 0x12)):
            vals[name] = self.uc.mem_read(base + off, 1)[0]
        vals["returned"] = ok
        vals["mask"] = self.group_masks[group]
        return vals

    def poll(self) -> list:
        return [(g, self.sample(g)) for g in range(GROUP_COUNT)]

    # ---- 折叠（真实固件代码） ---------------------------------------
    def clear_status(self) -> None:
        self.uc.mem_write(STATUS, b"\xFF" * STATUS_LEN)

    def status(self) -> bytes:
        return bytes(self.uc.mem_read(STATUS, STATUS_LEN))

    def state_bit(self, byte: int, bit: int) -> int:
        return (self.status()[byte] >> bit) & 1

    def collapse(self, mode: int, limit: int = 20_000) -> dict:
        """调真实的 CSwitchService 快路径，返回折叠后的 13 字节状态。

        mode 2 -> 资源 0x91 -> byte5.bit7
        mode 3 -> 资源 0x42 -> byte5.bit4
        mode 0/1 需要 CMatrixSwitchService 与拨轮/DPU 对象，暂未接。
        """
        entry = {2: COLLAPSE_MODE2, 3: COLLAPSE_MODE3}.get(mode)
        if entry is None:
            raise NotImplementedError("mode %r 的快路径尚未接通（需要 C-Core 对象）" % (mode,))
        # 停点必须放在 strb 之后：UC_HOOK_CODE 在指令**执行前**回调，
        # 停在 COLLAPSE_COMMIT(=strb 本身) 会让状态根本没写进去（本轮踩过）。
        out = self._invoke(entry, (), limit=limit, r4=OBJ,
                           stop_pcs=(COLLAPSE_SEND,))
        res = {"mode": mode, "stopped_at": out["stop_at"],
               "returned": out["ok"], "status": self.status()}
        out_bit = {2: BIT_91, 3: BIT_S1}[mode]
        res["bit"] = self.state_bit(out_bit[1], out_bit[2])
        res["resource"] = out_bit[0]
        return res

    # ---- 小工具 -----------------------------------------------------
    def _get32(self, addr: int) -> int:
        return int.from_bytes(bytes(self.uc.mem_read(addr, 4)), "little")

    def _put32(self, addr: int, value: int) -> None:
        value &= 0xFFFFFFFF
        off = addr - GPU_DEVICE_BASE
        if 0 <= off < GPU_DEVICE_SIZE:
            dev = self._gpio_device()
            if dev is not None:
                dev.set_word(off, value)
        self.uc.mem_write(addr, value.to_bytes(4, "little"))

    def _gpio_device(self):
        """板级表里那个覆盖 GPIO 页的设备（名字是 gpio，driver=shadow）。"""
        for d in getattr(self.cpu.router, "devices", ()):
            if d.base <= GPU_DEVICE_BASE < d.base + d.size:
                return d
        return None
