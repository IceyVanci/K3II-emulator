
"""宿主侧的「探针」原语：在不改固件的前提下，调用固件自己的函数、读写内核对象。

为什么需要这一层：
    本项目做实验时反复需要三件事——把某个任务唤醒、给某个内核对象置位、
    在客户机里调一次固件函数看它返回什么。之前这些都散在 _analysis/*.py 里，
    每个脚本各写一份，既不统一也容易踩同样的坑（例如假虚表没铺全、
    UC_HOOK_MEM_READ 的 value 恒为 0）。

    这里把它们收成一处，并把这些坑写进注释。

边界（必须守住）：
    * 不改固件镜像的任何字节；
    * 只调用固件**自己**的入口（内核原语、对象方法），不 hook 固件函数；
    * 调用完必须把 CPU 状态恢复原样，否则会污染后续运行与确定性。
"""

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_SP)

# 探针用的一块临时内存：放在 DRAM 之外的空地址，避免踩到固件的数据。
SCRATCH_BASE = 0x0F000000
SCRATCH_SIZE = 0x1000
RETURN_MAGIC = SCRATCH_BASE + 0x0FF0       # 调用返回时跳到这里，脚本据此判定「已返回」
STACK_TOP = SCRATCH_BASE + 0x07F0

# ---- 内核原语（本镜像实测） ----
KERNEL_MAKE_READY = 0x0213F068     # (TCB, flags)
KERNEL_MAKE_READY_RET = 0x0213F0C8  # (TCB, retcode)
EVENT_SEND = 0x0212A7DC            # (param_block)，param = {+0x00 句柄, +0x04 位图}
EVENT_SEND_PARAM = SCRATCH_BASE + 0x0E00

# ---- 内核对象表（实测） ----
OBJECT_TABLE = 0x40A01808
OBJECT_TABLE_SIZE = 210
OBJECT_STRIDE = 0x20

# ---- 任务控制块表（实测） ----
TCB_TABLE = 0x409F8008
TCB_STRIDE = 0xF0
TCB_STATE = 0x3B        # 1=运行 2=等待 4=就绪 8=休眠
TCB_WAIT_OBJ = 0x4C
TCB_SAVED_SP = 0xE0

STATE_RUNNING = 1
STATE_WAITING = 2
STATE_READY = 4
STATE_DORMANT = 8


def ensure_scratch(uc) -> None:
    """确保探针用的临时页已映射，并在返回点放一条自跳转指令。"""
    try:
        uc.mem_read(SCRATCH_BASE, 4)
    except Exception:
        uc.mem_map(SCRATCH_BASE, SCRATCH_SIZE)
    # b .  —— 让调用完成后停在这里，外部用 PC 判定
    uc.mem_write(RETURN_MAGIC, (0xEAFFFFFE).to_bytes(4, "little"))


class GuestCall:
    """在客户机里调用一次固件函数，返回后恢复 CPU 现场。

    用法：
        gc = GuestCall(cpu)
        ok = gc.call(0x02662C04, [0x41800000])
    """

    def __init__(self, cpu) -> None:
        self.cpu = cpu
        self.uc = cpu.mu
        ensure_scratch(self.uc)

    def call(self, entry: int, args=(), limit: int = 500_000, restore_sp=None):
        """调用 entry(args...)，最多执行 limit 条。

        返回 True 表示执行到了 RETURN_MAGIC（即函数返回了）。
        """
        uc = self.uc
        cpu = self.cpu
        from unicorn.arm_const import UC_ARM_REG_PC
        pc0 = uc.reg_read(UC_ARM_REG_PC)
        cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
        sp0 = uc.reg_read(UC_ARM_REG_SP)

        done = {"ok": False}

        def stop_at_return(uc_, address, size, user):
            if address == RETURN_MAGIC:
                done["ok"] = True
                uc_.emu_stop()

        hook = uc.hook_add(0x4, stop_at_return)   # UC_HOOK_CODE == 4

        # 关掉引擎自己的中断/定时器推进，避免探针期间被切走
        cpu._pending_irq = None
        cpu._irq_due = False
        cpu._due_irq = None
        cpu._wfi_resume = None
        cpu.timer_enable = False
        cpu.irq_period = 0

        uc.reg_write(UC_ARM_REG_CPSR, cpsr0 | 0x80)   # 关 IRQ
        uc.reg_write(UC_ARM_REG_LR, RETURN_MAGIC)
        uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
        for i, a in enumerate(args[:4]):
            uc.reg_write([UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3][i], a)

        cpu.max_ins = cpu.ins + limit
        cpu._stop_reason = ""
        try:
            cpu.run(entry=entry, max_ins=cpu.max_ins)
        except Exception:
            pass
        finally:
            uc.hook_del(hook)
            uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
            # 默认恢复调用前的 SP；但内核原语在一部分用法里要求调用者的 SP
            # 落回内核栈顶（0x409F7FF8），否则后续等待/唤醒会读到脏栈。
            uc.reg_write(UC_ARM_REG_SP, restore_sp if restore_sp else (sp0 or 0x409F7FF8))
        return done["ok"]

    # ---- 内核对象 -------------------------------------------------
    def _u32(self, addr: int):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 4)), "little")
        except Exception:
            return None

    def _u8(self, addr: int):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 1)), "little")
        except Exception:
            return None

    def _w32(self, addr: int, value: int) -> None:
        self.uc.mem_write(addr, (value & 0xFFFFFFFF).to_bytes(4, "little"))

    @staticmethod
    def object_address(handle: int) -> int:
        """句柄 → 对象地址。实测：h = (addr-0x40A01808)/0x20 + 1。"""
        return OBJECT_TABLE + (handle - 1) * OBJECT_STRIDE

    @staticmethod
    def object_handle(address: int) -> int:
        """对象地址 → 句柄。"""
        return (address - OBJECT_TABLE) // OBJECT_STRIDE + 1

    def object_handle_of(self, address: int):
        """读对象自己记录的句柄（+0x08）。0 表示未创建。"""
        return self._u32(address + 0x08)

    def post_event(self, handle: int, bits: int = 0xFFFFFFFF) -> bool:
        """用固件自己的事件 API 给事件对象置位。

        这比直接改 TCB 干净：它会同时更新对象 +0x1C 的状态位图，
        并按固件逻辑唤醒等待者。
        """
        if not (1 <= handle <= OBJECT_TABLE_SIZE):
            raise ValueError("句柄超出内核对象表范围: %r" % (handle,))
        self._w32(EVENT_SEND_PARAM, handle & 0xFFFFFFFF)
        self._w32(EVENT_SEND_PARAM + 4, bits & 0xFFFFFFFF)
        return self.call(EVENT_SEND, [EVENT_SEND_PARAM], 300_000)

    # ---- 任务 -----------------------------------------------------
    @staticmethod
    def tcb(slot: int) -> int:
        return TCB_TABLE + slot * TCB_STRIDE

    def task_state(self, slot: int):
        return self._u8(self.tcb(slot) + TCB_STATE)

    def task_wait_object(self, slot: int):
        return self._u32(self.tcb(slot) + TCB_WAIT_OBJ)

    def task_arg(self, slot: int):
        return self._u32(self.tcb(slot) + 0x0C)

    def task_main(self, slot: int):
        """任务入口 = [[arg]+8]（实测：通用入口桩 0x0270C1DC 就是这么取的）。"""
        arg = self.task_arg(slot)
        if not arg:
            return None
        vt = self._u32(arg)
        if not vt:
            return None
        return self._u32(vt + 8)

    def wake_task(self, slot: int, flags: int = 0) -> bool:
        """用内核原语把任务置为就绪。"""
        return self.call(KERNEL_MAKE_READY, [self.tcb(slot), flags], 300_000)

    def waiting_slots(self):
        out = []
        for slot in range(96):
            st = self.task_state(slot)
            if st is None:
                break
            if st == STATE_WAITING:
                out.append(slot)
        return out
