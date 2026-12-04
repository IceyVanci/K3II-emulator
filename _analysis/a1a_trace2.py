# -*- coding: utf-8 -*-
"""A-1a 第 12 步（动态·全仪表）：每次注入都用全新恢复的现场，只留这一次中断。

只为观察：不改固件、不改 k3ii，仅把模拟器自带的周期注入关掉，
让「这一次中断」成为唯一来源。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")
import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_LR,
                               UC_ARM_REG_R12, UC_ARM_REG_R1)
from k3ii.engine import snapshot as S

IMG = open("_analysis/p0_image.bin", "rb").read()
SNAP = S.read("_checkpoints/boot.k3s")

IRQPATH = [(0x02000018, 0x020000A0), (0x022EC29C, 0x022EC310),
           (0x02151BAC, 0x02151E00), (0x02127F00, 0x02128000),
           (0x025CD640, 0x025CD6A0), (0x026EC490, 0x026EC520),
           (0x022F3200, 0x022F4C00)]


def fresh():
    c, _ = S.restore(IMG, SNAP, mode="strict", with_devices=True)
    c.irq_period = 0          # 关掉模拟器自带的周期注入（建模开关，不是改固件）
    c.timer_enable = False
    c._pending_irq = None
    c._irq_due = False
    return c


def run_case(label, n, budget=60000, want_footprint=True):
    c = fresh()
    uc = c.mu
    log = []
    foot = []
    st = {"on": True, "r": None, "h": None, "rec": None}

    WATCH = {0x02000054: ("从 0xF810010C 读到的中断号", UC_ARM_REG_R3),
             0x0200007C: ("ip = 中断号&0x3FF + 0x20", UC_ARM_REG_R12),
             0x022EC2B4: ("向量表[ip] 的处理入口", UC_ARM_REG_LR),
             0x02151C0C: ("记录指针 = 表基址+ip*0x40", UC_ARM_REG_R0),
             0x02127F28: ("记录+4==0 -> 回落用表头+4", UC_ARM_REG_R4),
             0x02127F50: ("即将 blx 的处理函数", UC_ARM_REG_R4)}

    def on_code(uc_, addr, size, user):
        if not st["on"]:
            return
        w = WATCH.get(addr)
        if w is not None:
            log.append((c.ins, addr, w[0], uc_.reg_read(w[1])))
        if want_footprint and len(foot) < 3000:
            for lo, hi in IRQPATH:
                if lo <= addr < hi:
                    if not foot or foot[-1][1] != addr:
                        foot.append((c.ins, addr))
                    break

    uc.hook_add(UC_HOOK_CODE, on_code)

    iar0 = struct.unpack("<I", bytes(uc.mem_read(0xF810010C, 4)))[0]
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    pc0 = uc.reg_read(UC_ARM_REG_PC)

    c.irqs_raised += 1
    c._ic_pending(n)
    iar1 = struct.unpack("<I", bytes(uc.mem_read(0xF810010C, 4)))[0]
    taken0 = c.irqs_taken
    r = c.run(entry=pc0, max_ins=c.ins + budget)
    st["on"] = False
    pc1 = uc.reg_read(UC_ARM_REG_PC)

    print("=" * 78)
    print("=== %s   注入 IRQ %d (0x%X) ===" % (label, n, n))
    print("  注入前: pc=0x%08X cpsr=0x%08X(I=%d) [0xF810010C]=0x%X"
          % (pc0, cpsr0, (cpsr0 >> 7) & 1, iar0))
    print("  写状态字后            [0xF810010C]=0x%X" % iar1)
    print("  结果: ins=%d pc=0x%08X stop=%s irqs_taken +%d"
          % (c.ins, pc1, r["stop_reason"], c.irqs_taken - taken0))
    took = bool(log) or (c.irqs_taken - taken0) > 0
    print("  >>> 取走了吗: %s" % ("是" if took else "否"))
    print("  取值链（钩子在指令执行前触发，故读到的是上一条的结果）：")
    for ins, pc, name, val in log:
        print("     ins=%-11d pc=0x%08X  %-30s = 0x%08X" % (ins, pc, name, val))
    if log:
        entry = [x for x in log if x[1] == 0x022EC2B4]
        recp = [x for x in log if x[1] == 0x02151C0C]
        hnd = [x for x in log if x[1] == 0x02127F50]
        if recp:
            rp = recp[0][3]
            w4 = struct.unpack("<I", bytes(uc.mem_read(rp + 4, 4)))[0]
            print("  交叉核对: 记录 0x%08X 的 +0x04 直接读内存 = 0x%08X" % (rp, w4))
        if hnd:
            print("  交叉核对: 记录+4 得到 0x%08X，与 blx 目标 0x%08X %s"
                  % (w4 if recp else 0, hnd[0][3],
                     "一致" if recp and hnd[0][3] == w4 else "不一致"))
    print("  IRQ 路径 PC 足迹 %d 条:" % len(foot))
    for ins, pc in foot[:200]:
        print("     ins=%-11d 0x%08X" % (ins, pc))
    if len(foot) > 200:
        print("     ... 省略 %d 条" % (len(foot) - 200))
    print()
    return took


run_case("A. 真实系统 tick", 29)
run_case("B. 目标号 0xB0", 0xB0)
run_case("C. 对照：无处理函数的号 0x50", 0x50)
run_case("D. 边界：向量号 0x3FF（保留/伪中断）", 0x3FF, budget=2000)
run_case("E. 边界：中断号 0（被 0x0F 阈值分支吃掉）", 0x0, budget=4000)
