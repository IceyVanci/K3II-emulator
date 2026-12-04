"""DPU 端到端演示：零补丁驱动固件自己的层上传函数，把捕获结果导出成 PNG。

【语义未定：这是一张可视化调试图，不是屏幕截图】
  §29.5 写得很明确：五个上传窗口（0x20811000/12000/13000/14000/18000）里
  每个到底代表颜色平面、坐标还是属性，**尚未确定**。
  所以下面的渲染只是把 capture 里的原始寄存器值按「一个窗口一行、
  每条写按写入宽度拆成字节、字节值当灰度」的保守解释铺开——
  它证明的是「固件确实把数据写进了显示控制器，而且我们抓到了」，
  不是「屏幕会显示成这个样子」。真机语义要等真实显示列表样本。

【零固件补丁怎么做到】
  * 固件字节一个都不改（本次只读 _analysis/p0_image.bin）；
  * 输入是一个合成描述块，放在模拟器自己映射出来的临时页 0x0F000000；
  * 直接 bl 到固件自己的上传函数 0x024F4D14——
    §29.1 逐字扫描确认 0x024F4D14–0x024F4E60 内没有 svc；
    本轮反汇编发现函数体其实一直到 0x024F4E90 的 bx lr（多出 0x024F4E64 起
    的第 7 窗口循环），这段也没有 svc（实测：干净返回的那次 0 次异常），
    所以可以在干净上下文里直调，不会掉进内核门；
  * 输出是**固件自己**算出来并写进 0x2080001C 与五个窗口的值。
  方法照 _analysis/bs6_full.py（§29.3 的那次成功实验），
  但描述块补上了 +0x28（第 7 个窗口 0x20820000 的字节源指针，实测不填会跑飞）。

用法： py _analysis/dpu_demo.py
产物： _analysis/dpu_frame.png（调试图）、_analysis/dpu_capture.json（原始捕获）
"""

import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import unicorn
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP)

from k3ii.devices.dpu import COMMIT_OFF, DpuDevice, find_dpu
from k3ii.engine.cpu import Cpu

IMAGE = "_analysis/p0_image.bin"
UPLOAD_FN = 0x024F4D14          # 固件的层上传函数（无 SVC，§29.1）
COMMIT = 0x2080001C             # 提交寄存器
WINDOWS = (0x20811000, 0x20812000, 0x20813000, 0x20814000, 0x20818000)
PNG = "_analysis/dpu_frame.png"
JSON = "_analysis/dpu_capture.json"

BASE = 0x0F000000               # 模拟器自己的临时页，不碰固件
STUB = BASE + 0x7FF0            # 返回桩：b . （死循环，由代码钩子停住）
DESC = BASE + 0x1000            # 描述块
SRC = {"A": BASE + 0x1100, "B": BASE + 0x1200, "C": BASE + 0x1300,
       "D": BASE + 0x1400, "E": BASE + 0x1500,
       "F": BASE + 0x1600, "G": BASE + 0x1700, "H": BASE + 0x1800,
       # +0x28：字节展开窗口（0x20820000）的源指针，实测自 0x024F4E64 ldr r3,[r0,#0x28]
       "X": BASE + 0x1900}


def u32(uc, addr):
    try:
        return int.from_bytes(bytes(uc.mem_read(addr, 4)), "little")
    except Exception:
        return 0


def grad(nbytes, step=3, base=0):
    """造一段灰度渐变字节：渲染时四条窗口各行才有明显不同的纹理。"""
    return bytes((base + i * step) & 0xFF for i in range(nbytes))


def main():
    img = open(IMAGE, "rb").read()
    cpu = Cpu(img, mode="strict", with_devices=True)
    boot = cpu.run(max_ins=4_000_000)
    print("1) 严格模式启动：ins=%d stop=%s（零补丁基线）"
          % (boot["instructions"], boot["stop_reason"]))
    if boot["instructions"] != 3539094:
        print("   [WARN] 启动指令数不是 3,539,094，先别信后面的结果")

    dpu = find_dpu(cpu)
    assert isinstance(dpu, DpuDevice), "板级表里没有 dpu 设备"
    uc = cpu.mu

    # ---- 2) 临时页 + 返回桩 ----
    try:
        uc.mem_read(BASE, 4)
    except Exception:
        uc.mem_map(BASE, 0x8000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")     # b .

    # ---- 3) 合成描述块（格式见 §29.4） ----
    N, M = 4, 2
    # 每个源用不同步长的渐变，这样渲染图里每一行都能区分（合成数据，语义未定）
    uc.mem_write(SRC["A"], grad(N * 32, step=3, base=0x00))     # A: N*8 个 u32
    uc.mem_write(SRC["B"], grad(N * 16, step=1, base=0x40))     # B: N*8 个 u16
    uc.mem_write(SRC["C"], grad(N * 32, step=5, base=0x80))     # C: N*8 个 u32
    uc.mem_write(SRC["D"], grad(N * 8, step=7, base=0x10))      # D: N*4 个 u16
    uc.mem_write(SRC["E"], grad(N * 32, step=2, base=0x20))     # E: N*32 个 u8
    uc.mem_write(SRC["F"], grad(M * 32, step=4, base=0x60))     # F: M*8 个 u32
    uc.mem_write(SRC["G"], grad(M * 32, step=9, base=0xA0))     # G: M*8 个 u32
    uc.mem_write(SRC["H"], grad(M * 16, step=11, base=0xC0))    # H: M*4 个 u16
    uc.mem_write(SRC["X"], grad(max(N, M) * 128, step=7, base=0x30))  # 展开窗口字节源
    uc.mem_write(DESC, b"".join(struct.pack("<I", x) for x in
                                [N, SRC["A"], SRC["B"], SRC["C"], SRC["D"],
                                 SRC["E"], M, SRC["F"], SRC["G"], SRC["H"]]))
    # 描述块 +0x28 本轮实测是「字节展开窗口 0x20820000 的源指针」；
    # 不填它，0x024F4E84 就会从 0 号地址取字节并跑飞（踩过，见 dpu_notes.md）。
    uc.mem_write(DESC + 0x28, struct.pack("<I", SRC["X"]))
    print("2) 合成描述块：N=%d M=%d 放在 0x%08X（模拟器临时页，不是固件）"
          % (N, M, DESC))

    # ---- 4) 干净上下文里直调固件上传函数（照 bs6_full.py 的做法） ----
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    cpu._pending_irq = None
    cpu._irq_due = False
    cpu._due_irq = None
    cpu._wfi_resume = None
    cpu.timer_enable = False
    cpu.irq_period = 0
    uc.reg_write(UC_ARM_REG_CPSR, cpsr0 | 0x80)      # 直调期间屏蔽中断
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_SP, BASE + 0x7F00)
    uc.reg_write(UC_ARM_REG_R0, DESC)
    state = {"returned": False}

    def on_code(uc_, address, size, user):
        if address == STUB:
            state["returned"] = True
            unicorn.Uc.emu_stop(uc_)

    hook = uc.hook_add(unicorn.UC_HOOK_CODE, on_code)
    ins_before = cpu.ins
    stats = cpu.run(entry=UPLOAD_FN, max_ins=ins_before + 200_000)
    uc.hook_del(hook)
    print("3) 直调 0x%08X：返回=%s stop=%s 停在 pc=0x%08X；本次执行 %d 条（不计入基线）"
          % (UPLOAD_FN, state["returned"], stats["stop_reason"],
             uc.reg_read(UC_ARM_REG_PC), cpu.ins - ins_before))
    if not state["returned"]:
        print("   [FAIL] 没回到返回桩，后面的帧不可信")

    # ---- 5) 报告捕获 ----
    commit_value = u32(uc, COMMIT)
    print("4) 提交寄存器 0x%08X = 0x%08X（期望 (M<<8)|N = 0x%08X）"
          % (COMMIT, commit_value, (M << 8) | N))
    dpu.finalize()
    print("   DPU：提交 %d 次，上传写 %d 条，展开窗口(M*128) %d 条，其它写 %d 条，帧 %d 个"
          % (dpu.commits, dpu.hits, dpu.expand_writes, dpu.other_writes,
             len(dpu.frames)))
    for name, addr in zip("ABCDE", WINDOWS):
        vals = " ".join("0x%08X" % u32(uc, addr + i * 4) for i in range(4))
        print("   窗口 %s 0x%08X 前 4 字：%s" % (name, addr, vals))
    print("   展开窗口 0x20820000 前 4 字：%s（字节→字展开，任务指定捕获区间之外）"
          % " ".join("0x%08X" % u32(uc, 0x20820000 + i * 4) for i in range(4)))
    if dpu.frames:
        f = dpu.frames[0]
        print("   帧 0：ins=%d 提交值=0x%08X n=%d m=%d capture=%d 条"
              % (f["ins"], f["value"], f["n"], f["m"], len(f["capture"])))
        for w, cnt in dpu.window_counts(0).items():
            print("     窗口 0x%08X：%d 条" % (w if w else 0, cnt))

    # ---- 6) 导出 ----
    if not dpu.frames:
        print("[FAIL] 没有捕获到帧，无法出图")
        return 2
    dpu.dump_json(JSON)
    w, h = dpu.render_png(0, PNG, scale=4)
    print("5) 已导出：%s（%d x %d，灰度调试图）与 %s" % (PNG, w, h, JSON))
    print("   注意：语义未定，这是可视化调试图，不是屏幕截图。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
