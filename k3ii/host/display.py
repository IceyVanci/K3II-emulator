# -*- coding: utf-8 -*-
"""显示驱动 host 探针：把一帧描述块交给**固件自己的**层上传函数，观测 DPU 落点。

【它是什么 / 不是什么】
  是：把一帧数据写进模拟器自己的临时页，然后 bl 到固件的层上传函数 0x024F4D14，
      让**固件自己**算出提交值、自己把数据写进显示控制器窗口，我们只观测。
      固件字节一个都不改（零补丁）。
  不是：不是一个「帧生产者」。真机的帧来自 UI / 取景管线，这条链路在本项目里还没跑通
      （原因见 docs/PENTAX-K3II-缺失项总表-2026-12-05.md 的 D 条目）。
      所以这里给的是**合成帧**：证明「驱动 → 显示控制器」这一段是通的。

【与 k3ii/host/keypad.py 的关系】
  同一类东西：host 侧探针，负责在固件自然路径跑不到时提供输入，不改固件、不改设备行为。

【字段来源（全部实测，出处 _analysis/dpu_demo.py 与 §29.4）】
  * 描述块 = 10 个字：[N, A, B, C, D, E, M, F, G, H]；
  * 描述块 +0x28 = 字节展开窗口 0x20820000 的源指针（不填会从 0 号地址取字节并跑飞）；
  * 提交寄存器 0x2080001C 的值 = (M << 8) | N；
  * 五个层窗口 0x20811000/12000/13000/14000/18000。
"""

import struct

from ..devices.dpu import COMMIT_OFF, DpuDevice, find_dpu

# 固件侧（只读调用，不修改）
FRAME_FN = 0x024F4D14

# 模拟器自己的临时页（不在板级表里，固件不知道它的存在）
SCRATCH_BASE = 0x0F000000
SCRATCH_SIZE = 0x8000
STUB_OFF = 0x7FF0          # 返回桩：b .
SP_OFF = 0x7F00
DESC_OFF = 0x1000
SRC_OFF = {"A": 0x1100, "B": 0x1200, "C": 0x1300, "D": 0x1400,
           "E": 0x1500, "F": 0x1600, "G": 0x1700, "H": 0x1800,
           "X": 0x1900}


def gradient(nbytes: int, step: int = 3, base: int = 0) -> bytes:
    """造一段灰度渐变字节：渲染时各窗口的行才有可区分的纹理（合成数据）。"""
    return bytes((base + i * step) & 0xFF for i in range(int(nbytes)))


def default_sources(n: int = 4, m: int = 2) -> dict:
    """默认合成源：每个窗口用不同步长，便于在渲染图里区分。"""
    return {
        "A": gradient(n * 32, step=3, base=0x00),
        "B": gradient(n * 16, step=1, base=0x40),
        "C": gradient(n * 32, step=5, base=0x80),
        "D": gradient(n * 8, step=7, base=0x10),
        "E": gradient(n * 32, step=2, base=0x20),
        "F": gradient(m * 32, step=4, base=0x60),
        "G": gradient(m * 32, step=9, base=0xA0),
        "H": gradient(m * 16, step=11, base=0xC0),
        "X": gradient(max(n, m) * 128, step=7, base=0x30),
    }


class DisplayProbe:
    """host 侧显示探针：准备一帧 → 调固件上传函数 → 读回 DPU 捕获。"""

    def __init__(self, cpu, base: int = SCRATCH_BASE,
                 size: int = SCRATCH_SIZE) -> None:
        self.cpu = cpu
        self.base = int(base)
        self.size = int(size)
        self.dpu = find_dpu(cpu)
        if not isinstance(self.dpu, DpuDevice):
            raise RuntimeError("板级表里没有 dpu 设备")
        self.pushes = 0

    # ---- 内部 ----------------------------------------------------
    def _ensure_scratch(self):
        uc = self.cpu.mu
        try:
            uc.mem_read(self.base, 4)
        except Exception:
            uc.mem_map(self.base, self.size)
        return uc

    def _u32(self, addr: int) -> int:
        try:
            return int.from_bytes(bytes(self.cpu.mu.mem_read(addr, 4)), "little")
        except Exception:
            return 0

    def prepare(self, n: int = 4, m: int = 2, sources=None) -> int:
        """写好源缓冲与描述块，返回描述块地址。"""
        uc = self._ensure_scratch()
        src = dict(default_sources(n, m) if sources is None else sources)
        for key, off in SRC_OFF.items():
            data = src.get(key, b"")
            if data:
                uc.mem_write(self.base + off, data)
        desc = self.base + DESC_OFF
        words = [n, self.base + SRC_OFF["A"], self.base + SRC_OFF["B"],
                 self.base + SRC_OFF["C"], self.base + SRC_OFF["D"],
                 self.base + SRC_OFF["E"], m, self.base + SRC_OFF["F"],
                 self.base + SRC_OFF["G"], self.base + SRC_OFF["H"]]
        uc.mem_write(desc, b"".join(struct.pack("<I", w & 0xFFFFFFFF) for w in words))
        uc.mem_write(desc + 0x28, struct.pack("<I", self.base + SRC_OFF["X"]))
        return desc

    def push(self, n: int = 4, m: int = 2, sources=None,
             fn: int = FRAME_FN, max_ins: int = 200_000) -> dict:
        """调一次固件上传函数。返回观测结果；不修改固件字节。"""
        uc = self._ensure_scratch()
        desc = self.prepare(n, m, sources)
        stub = self.base + STUB_OFF
        uc.mem_write(stub, b"\xFE\xFF\xFF\xEA")       # b .

        # 保存现场：探针可以反复调用，不污染主状态
        from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR,
                                       UC_ARM_REG_PC, UC_ARM_REG_SP,
                                       UC_ARM_REG_R0)
        cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
        lr0 = uc.reg_read(UC_ARM_REG_LR)
        sp0 = uc.reg_read(UC_ARM_REG_SP)
        pc0 = uc.reg_read(UC_ARM_REG_PC)
        r00 = uc.reg_read(UC_ARM_REG_R0)

        self.cpu._pending_irq = None
        self.cpu._irq_due = False
        self.cpu._due_irq = None
        self.cpu._wfi_resume = None
        timer0 = self.cpu.timer_enable
        self.cpu.timer_enable = False
        uc.reg_write(UC_ARM_REG_CPSR, cpsr0 | 0x80)   # 直调期间屏蔽中断
        uc.reg_write(UC_ARM_REG_LR, stub)
        uc.reg_write(UC_ARM_REG_SP, self.base + SP_OFF)
        uc.reg_write(UC_ARM_REG_R0, desc)

        state = {"returned": False}

        def on_code(uc_, address, size, user):
            if address == stub:
                state["returned"] = True
                uc_.emu_stop()

        import unicorn
        hook = uc.hook_add(unicorn.UC_HOOK_CODE, on_code)
        ins0 = self.cpu.ins
        try:
            stats = self.cpu.run(entry=fn, max_ins=ins0 + int(max_ins))
            stop = stats.get("stop_reason")
        finally:
            uc.hook_del(hook)
            uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
            uc.reg_write(UC_ARM_REG_LR, lr0)
            uc.reg_write(UC_ARM_REG_SP, sp0)
            uc.reg_write(UC_ARM_REG_R0, r00)
            uc.reg_write(UC_ARM_REG_PC, pc0)
            self.cpu.timer_enable = timer0
            self.cpu._stop_reason = ""
        self.pushes += 1
        commit = self._u32(self.dpu.base + COMMIT_OFF)
        expected = ((m & 0xFF) << 8) | (n & 0xFF)
        return {
            "returned": state["returned"],
            "stop": stop,
            "instructions": self.cpu.ins - ins0,
            "commit": commit,
            "commit_expected": expected,
            "frames": len(self.dpu.frames),
            "hits": self.dpu.hits,
            "expand_writes": self.dpu.expand_writes,
        }

    # ---- 观测 ----------------------------------------------------
    def finalize(self):
        self.dpu.finalize()

    def window_words(self, index: int = 0, count: int = 4) -> dict:
        out = {}
        for w in self.dpu.window_counts(index):
            if not w:
                continue
            out[w] = [self._u32(self.dpu.base + w + i * 4) for i in range(count)]
        return out

    def render_png(self, path, index: int = 0, scale: int = 4):
        return self.dpu.render_png(index, str(path), scale=scale)
