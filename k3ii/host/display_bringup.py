# -*- coding: utf-8 -*-
"""显示驱动上电 + 提交：全部走**固件自己的 API 链**（零补丁）。

与 k3ii/host/display.py 的分工：
  display.py         = 旁路探针：直接 bl 层上传函数 0x024F4D14，用于验证「驱动→DPU」这一段；
  display_bringup.py = 真实链：init → claim → setmode(flag=1) → claim → setlayers → drv_upload，
                       每一步都是固件自己的函数，我们只在**真实任务上下文**里替服务层按下按钮。

前置条件（实测）：CPU 必须处于「显示任务已存在、且能被事件 107/0x01 唤醒」的状态。
  项目里的 _checkpoints/boot.k3s 满足；
  **全新启动 3.6M 条不满足** —— 84 个任务要到 tick≈11238 才批量创建，那时才会出现显示任务。
  所以本模块需要检查点；检查点不进 git（_checkpoints/ 被忽略），换机器要先重新生成。

关键实测结论（决定了这些常量）：
  * setmode 的**第一个参数**就是模块状态 +0x0C（反汇编 0x024F348C `str r5,[r1,#0xc]`）；
    传 0 会让后面所有上传被 `0x024F43D0` 的门禁挡住，传 1 才通过。
  * setlayers 需要先「claim」把所有权位（状态 +0x08）置成 7，否则 `0x024F3E2C` 返回 -5。
  * 描述符 = 包装对象 +0x3C；应用层从未填过它；这里只把 +0x10 与宽高补成合法值。

"""

import struct

from ..devices.dpu import find_dpu
from .display import SCRATCH_BASE, SCRATCH_SIZE, STUB_OFF, DisplayProbe

# 固件侧入口（全部只读调用）
PUMP = 0x024F4ABC
API_INIT = 0x024B6FE8          # b 0x024F3100
API_CLAIM = 0x024B73BC         # 0x024F4144：把所有权位置 7
DRIVER_SETMODE = 0x024F320C
API_SETLAYERS = 0x024B72B4     # bl 0x024F3C20
DRV_UPLOAD = 0x024F41A8

# 状态与对象（实测地址）
STATE_BLOCK = 0x4041E878
STATE_FLAG = 0x0C              # setmode 第一参数写这里
STATE_LAYERS = 0x18
CAPACITY = 0x4041E8D0
DESC_OBJ = 0x40B6280C          # = 包装对象 0x40B627D0 + 0x3C
TRIPLE_OBJ = 0x8044DED0

# 事件：显示任务等的是句柄 107 的 bit0
EVENT_HANDLE = 107
EVENT_BIT = 0x01

# 临时页内的布局（与 display.py 的布局错开，避免互相踩）
MODE_OFF = 0x6000
LAYER_OFF = 0x5000
REPLAY_SP_OFF = 0x7000

MODE_W, MODE_H = 1280, 720
LAYER_W, LAYER_H = 320, 240


def _mode_block(w=MODE_W, h=MODE_H):
    """setmode 的参数块（9 个字；字段含义见记录 M5-J 的校验规格表）。"""
    return b"".join(struct.pack("<I", x) for x in (0, 0, 0, w, h, 0, 0, w, h))


def _layer_block(w=MODE_W, h=MODE_H, lw=LAYER_W, lh=LAYER_H):
    """setlayers 的帧配置块（0x40 字节，1 层）。"""
    buf = bytearray(0x40)
    buf[0] = 2          # 像素格式
    buf[1] = 2          # 第二格式
    buf[0x1C] = 0x10    # 粒度：2 的幂
    buf[0x1D] = 1       # 层数
    struct.pack_into("<I", buf, 0x0C, w)
    struct.pack_into("<I", buf, 0x10, h)
    struct.pack_into("<I", buf, 0x14, 640)     # pitch <= 0x280
    struct.pack_into("<I", buf, 0x18, h)
    o = 0x20
    struct.pack_into("<I", buf, o + 8, lw)
    struct.pack_into("<I", buf, o + 0x0C, lh)
    struct.pack_into("<H", buf, o + 0x10, 1)
    struct.pack_into("<H", buf, o + 0x12, 0x7FFF)   # 哨兵
    struct.pack_into("<H", buf, o + 0x14, 0x7FFF)
    buf[o + 0x16] = 4
    buf[o + 0x17] = 2
    buf[o + 0x18] = 2
    return bytes(buf)


class DisplayBringup:
    """把显示驱动上电并提交一帧（全部用固件自己的 API）。"""

    def __init__(self, cpu, base=SCRATCH_BASE, size=SCRATCH_SIZE, dpu=None):
        self.cpu = cpu
        self.base = int(base)
        self.size = int(size)
        self.uc = cpu.mu
        self.dpu = dpu if dpu is not None else find_dpu(cpu)
        self.stub = self.base + STUB_OFF
        self._busy = False
        self.ret = {}            # 各步骤返回值
        self._pumped = False
        self._step_hooks = []
        self._ensure_scratch()
        self._stub_hit = False
        self._install_stub_hook()

    # ---- 基础设施 -------------------------------------------------
    def _ensure_scratch(self):
        try:
            self.uc.mem_read(self.base, 4)
        except Exception:
            self.uc.mem_map(self.base, self.size)
        self.uc.mem_write(self.stub, b"\xFE\xFF\xFF\xEA")     # b .

    def _install_stub_hook(self):
        import unicorn
        state = self

        def on_code(uc, address, size, user):
            if address == state.stub:
                state._stub_hit = True
                uc.emu_stop()

        self.uc.hook_add(unicorn.UC_HOOK_CODE, on_code, None, self.stub, self.stub)

    def _regs(self):
        from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                       UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5,
                                       UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8,
                                       UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                                       UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
                                       UC_ARM_REG_PC, UC_ARM_REG_CPSR)
        return [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
                UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
                UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,
                UC_ARM_REG_CPSR]

    def _u32(self, addr):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(addr, 4)), "little")
        except Exception:
            return None

    def call(self, fn, r0=0, r1=0, r2=0, r3=0, sp=None, limit=80_000):
        """在**当前上下文**里直调固件函数；返回 r0（未回到桩则为 None）。"""
        from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                       UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR)
        from unicorn import UcError
        regs = self._regs()
        saved = [self.uc.reg_read(r) for r in regs]
        self._busy = True
        self._stub_hit = False
        # 注意：这里**不**改 CPSR / 不屏蔽中断——显示上电链（setmode/setlayers/upload）
        # 需要**真实任务上下文**才能返回 0（实测：强行改成 SVC+屏蔽后整条链会失败）。
        # 「跑过一段的机器上直调偶发失败」的隔离问题改由调用方负责（见 FirmwareText._call）。
        self.uc.reg_write(UC_ARM_REG_LR, self.stub)
        self.uc.reg_write(UC_ARM_REG_R0, r0)
        self.uc.reg_write(UC_ARM_REG_R1, r1)
        self.uc.reg_write(UC_ARM_REG_R2, r2)
        self.uc.reg_write(UC_ARM_REG_R3, r3)
        if sp is not None:
            self.uc.reg_write(UC_ARM_REG_SP, sp)
        try:
            # 清翻译块缓存：区间钩子在 TB 缓存命中后可能不再触发，直调会跑满预算
            # （详见 k3ii/host/fwtext.py 同名注释与 _analysis/m16_slowwhy*.py）
            try:
                self.uc.ctl_flush_tb()
            except Exception:
                pass
            self.cpu.run(entry=fn, max_ins=self.cpu.ins + int(limit))
        except UcError:
            pass
        finally:
            ret = self.uc.reg_read(UC_ARM_REG_R0) if self._stub_hit else None
            for r, v in zip(regs, saved):
                self.uc.reg_write(r, v)
            self.cpu._stop_reason = ""
            self._busy = False
        return ret

    def deliver(self, handle=EVENT_HANDLE, bit=EVENT_BIT, limit=200_000):
        """用固件的事件核心投递一次事件（干净上下文）。"""
        from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR,
                                       UC_ARM_REG_SP, UC_ARM_REG_CPSR)
        from unicorn import UcError
        event_core = 0x0212A6E0
        regs = self._regs()
        saved = [self.uc.reg_read(r) for r in regs]
        c0 = self.uc.reg_read(UC_ARM_REG_CPSR)
        t0 = self.cpu.timer_enable
        self.cpu._pending_irq = None
        self.cpu._irq_due = False
        self.cpu._due_irq = None
        self.cpu._wfi_resume = None
        self.cpu.timer_enable = False
        self.uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
        self.uc.reg_write(UC_ARM_REG_LR, self.base + 0x4000)
        self.uc.reg_write(UC_ARM_REG_SP, self.base + 0x3000)
        self.uc.reg_write(UC_ARM_REG_R0, handle)
        self.uc.reg_write(UC_ARM_REG_R1, bit)
        self.uc.mem_write(self.base + 0x4000, b"\xFE\xFF\xFF\xEA")
        try:
            self.cpu.run(entry=event_core, max_ins=self.cpu.ins + int(limit))
        except UcError:
            pass
        for r, v in zip(regs, saved):
            self.uc.reg_write(r, v)
        self.cpu.timer_enable = t0
        self.cpu._stop_reason = ""

    # ---- 主流程 ---------------------------------------------------
    def _patch_descriptor(self):
        tri = self._u32(TRIPLE_OBJ)
        if tri:
            self.uc.mem_write(tri + 8, struct.pack("<I", LAYER_W))
            self.uc.mem_write(tri + 0x0C, struct.pack("<I", LAYER_H))
        self.uc.mem_write(DESC_OBJ + 0x10, struct.pack("<I", 0))

    def _chain(self):
        """上电五步 + 重放一次上传（全部固件函数）。"""
        self.ret["init"] = self.call(API_INIT)
        self.ret["claim1"] = self.call(API_CLAIM)
        self.uc.mem_write(self.base + MODE_OFF, _mode_block())
        self.ret["setmode"] = self.call(DRIVER_SETMODE, 1, self.base + MODE_OFF)
        self.ret["claim2"] = self.call(API_CLAIM)
        self.uc.mem_write(self.base + LAYER_OFF, _layer_block())
        self.ret["setlayers"] = self.call(API_SETLAYERS, self.base + LAYER_OFF, 0)
        self._patch_descriptor()
        stack = self.base + REPLAY_SP_OFF
        words = (0x0090E900, 0x027957FC, 0x80499010, 0x0090E900, 0, 0)
        self.uc.mem_write(stack, b"".join(struct.pack("<I", w) for w in words))
        self.ret["upload"] = self.call(DRV_UPLOAD, DESC_OBJ, TRIPLE_OBJ,
                                       r2=2, r3=0x80499010, sp=stack, limit=200_000)

    def bring_up(self, wait_ins=400_000):
        """投递显示任务事件 → 在它第一次 pump 时完成上电 + 上传。返回摘要。"""
        import unicorn
        state = self

        def on_pump(uc, address, size, user):
            if state._busy or state._pumped:
                return
            state._pumped = True
            state._chain()

        hook = self.uc.hook_add(unicorn.UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
        try:
            self.deliver()
            self.cpu.timer_enable = True
            self.cpu._stop_reason = ""
            from unicorn import UcError
            from unicorn.arm_const import UC_ARM_REG_PC
            try:
                self.cpu.run(entry=self.uc.reg_read(UC_ARM_REG_PC),
                             max_ins=self.cpu.ins + int(wait_ins))
            except UcError:
                pass
        finally:
            self.uc.hook_del(hook)
        if not self._pumped:
            return {"ok": False, "reason": "pump-not-reached", "steps": self.ret}
        if self.dpu is not None:
            self.dpu.finalize()
        return {
            "ok": True,
            "steps": dict(self.ret),
            "state": self.state_words(),
            "capacity": self.capacity(),
            "commits": None if self.dpu is None else self.dpu.commits,
            "frames": None if self.dpu is None else len(self.dpu.frames),
            "upload_writes": None if self.dpu is None else self.dpu.hits,
            "expand_writes": None if self.dpu is None else self.dpu.expand_writes,
        }

    # ---- 观测 -----------------------------------------------------
    def state_words(self, count=8):
        return [self._u32(STATE_BLOCK + 4 * i) for i in range(count)]

    def capacity(self):
        return (self._u32(CAPACITY), self._u32(CAPACITY + 4))

    def render_png(self, path, index=0, scale=2):
        if self.dpu is None:
            raise RuntimeError("没有 dpu 设备")
        return self.dpu.render_png(index, str(path), scale=scale)

