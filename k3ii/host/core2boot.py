# -*- coding: utf-8 -*-
"""第二核（C-Core）**按固件自己的协议**启动 —— 可复用的一份（2026-12-13 实测版）。

【为什么入口是 0x02000200 而不是 0x02020100】
    固件的复位向量会自己判身份：
        0x02000200  写 0xC0001FFC = 0xFFFFFFFF -> 读 MIDR -> 与 part 0xC090（Cortex-A9）比较
        不相等（"我不是 A9"）-> 0x02000420 自旋等 0xC0001FFC == 0xA55A5AA5
        -> 0x02000434  ldr r0,=0x02020100 ; bx r0   -> 第二核主体
    Unicorn 默认核 MIDR = 0x412FC0F1（part 0xC0F），天然不命中 0xC090 ⇒ **不需要改 MIDR**。
    （详见 _analysis/m24_core1boot_report.md 与 m23_core1_report.md）

【唯一需要"按硬件语义建模"的地方】
    第二核复位第一条指令会把交班字写成 0xFFFFFFFF，所以必须等它自旋到第 2 圈，
    再把 A9 写下的 0xA55A5AA5 投进 0xC0001FFC（共享 SRAM 的跨核可见性）。值是**从宿主内存读出来的**，
    不是常量。控制组（不投递）会一直自旋。

【跑到哪 / 缺口在哪】
    10 项初始化表（0x020D524C）会把 ROM 内容装进低 ITCM / ITCM / 0x01000000 代码 SRAM / DRAM，实测全通；
    已知缺口是 ITCM 开头 0x00100000-0x001027FF（10 KB）—— 没有任何表项覆盖，却有 100+ 函数指针指向它，
    一旦调用到就执行零字节。这是当前唯一还开着的口子。
"""

import collections

import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

from ..engine import secondcore as SC2

ENTRY = 0x02000200          # 复位向量（**不是** 0x02020100）
HANDOFF = 0xC0001FFC
SPIN_LD = 0x02000424        # 自旋循环头：ldr r1,[0xC0001FFC]
MILESTONES = (
    (0x02000208, "复位第一条动作：0xC0001FFC <- 0xFFFFFFFF"),
    (0x02000228, "bne：判定「我不是 Cortex-A9」"),
    (0x02000424, "自旋循环头（等交班字）"),
    (0x02000434, "见到交班字 -> ldr r0,=0x02020100"),
    (0x02020100, "第二核主体入口"),
    (0x0202025C, "p15 c9 c1：设 TCM 基址"),
    (0x02020FF8, "16 KiB 拷贝开始（0x020CC000 -> 0x40000000）"),
    (0x02021014, "16 KiB 拷贝结束"),
    (0x020214FC, "C 启动继续（目标里程碑）"),
)
COPY_SRC, COPY_DST, COPY_BYTES = 0x020CC000, 0x40000000, 0x4000

# 【2026-12-13 18:1x 实测】第 16,480 条：0x020B4D44 用 mcr p15,0,r1,c1,c0,0 把 SCTLR 写成 0x00C5127F（M=1 ⇒ 打开 MMU；
# TTBR 在 0x020B4CD0 写成 0x40000000）。第二核自己的页表里 0x00000000-0x000FFFFF 那 1 MB 段是 **AP=2（仅特权）**，
# 而第 418,334 条它在 User 模式（第 59,312 条由 0x020B5158 的 subs pc,lr,#4 进入）调 0x0100F3A8 -> b 0x3C，
# 于是必然 prefetch abort —— 真机同样如此，不是本模拟器的 bug。
# "off" 是**明确标注的诊断模式**：跳过这次 SCTLR 写（等价于本模拟器让第二核保持物理寻址），
# 这样它能继续跑（实测 2,000,000 条、零非 SVC 异常、走通 thunk -> 0x3C -> 0x40 -> 代码 SRAM）。
# 详见 _analysis/m25_core1_report.md §6 与 m27a_sctlr.py / m27b_pagetable.py。
SCTLR_WRITE = 0x020B4D44    # mcr p15,0,r1,c1,c0,0
SCTLR_NEXT = 0x020B4D48     # bx lr（跳过写）
MMU_MODES = ("strict", "off")


def _u32(mu, addr):
    try:
        return int.from_bytes(bytes(mu.mem_read(addr, 4)), "little")
    except Exception:
        return None


def host_handoff(host_cpu, max_ins=700_000, magic=0xA55A5AA5):
    """取 A9 写下的交班字。

    三种情况都要能处理（run_demo 里宿主可能已经跑到稳态了）：
      1. 内存里已经是 magic -> 直接返回；
      2. 还没到 -> 挂写钩子、从**当前 PC** 继续跑（不能再从复位向量重跑）；
      3. 跑完仍没有 -> None。
    """
    cur = _u32(host_cpu.mu, HANDOFF)
    if cur == magic:
        return cur
    got = {}

    def on_w(uc, access, address, size, value, user):
        if address <= HANDOFF < address + size and value:
            got["value"] = value & 0xFFFFFFFF

    h = host_cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    try:
        # 刚建好的机器从复位向量起跑；已经跑过的机器从当前 PC 续跑（不要重跑复位）。
        if host_cpu.ins == 0:
            entry, target = ENTRY, int(max_ins)
        else:
            entry, target = host_cpu.mu.reg_read(UC_ARM_REG_PC), host_cpu.ins + int(max_ins)
        host_cpu.run(entry=entry, max_ins=target)
    finally:
        try:
            host_cpu.mu.hook_del(h)
        except Exception:
            pass
    return got.get("value") or _u32(host_cpu.mu, HANDOFF)


def boot(host_cpu, max_ins=600_000, chunk=100_000, deliver_iter=2, mmu="strict"):
    """按协议启动第二核，返回一份可打印/可断言的结果字典。

    mmu="strict"（默认）：完全照固件语义跑 —— 它会在第 16,480 条打开 MMU，
        之后 User 模式调"仅特权页"里的函数必然 prefetch abort（真机同）。
    mmu="off"：诊断模式 —— 跳过那次 SCTLR 写，第二核保持物理寻址，
        可以越过 418,334 那条路径继续跑（实测 2,000,000 条、零非 SVC 异常）。
    """
    if mmu not in MMU_MODES:
        raise ValueError("mmu 只能是 %r，收到 %r" % (MMU_MODES, mmu))
    value = host_handoff(host_cpu)
    if value is None:
        return {"ok": False, "reason": "宿主没有写出交班字", "milestones": {}}

    sc = SC2.SecondCore(host_cpu, entry=ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "skipped_sctlr": 0,
          "ms": {}, "ms_order": [], "hot": collections.Counter()}

    def on_code(u, address, size, user):
        st["n"] += 1
        st["hot"][address] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= deliver_iter:
                u.mem_write(HANDOFF, value.to_bytes(4, "little"))
                st["delivered"] = True
        if address in dict(MILESTONES):
            if address not in st["ms"]:
                st["ms"][address] = st["n"]
                st["ms_order"].append(address)
        if mmu == "off" and address == SCTLR_WRITE:
            st["skipped_sctlr"] += 1
            u.reg_write(UC_ARM_REG_PC, SCTLR_NEXT)   # 只跳过 SCTLR 写，下一条照常执行
            return

    uc.hook_add(UC_HOOK_CODE, on_code)
    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, ENTRY)
    sc.pc = ENTRY
    reason = "count"
    while st["n"] < max_ins:
        r = sc.run(max_ins=chunk, timeout_s=60.0)
        if r["reason"] != "count":
            reason = r["reason"]
            break
        if r["guard"]:
            reason = "pc-guard"
            break

    src = bytes(uc.mem_read(COPY_SRC, COPY_BYTES))
    dst = bytes(uc.mem_read(COPY_DST, COPY_BYTES))
    # 【E46/E47】固件把 pabt 设计成「打印 Fatal Error … + b . 死循环」；
    # 本模拟器（Unicorn 的 MMU）**无法执行 AP=2 页**，所以不去跑那个处理器，
    # 而是把"固件会说什么"如实报出来 —— 这是**建模**，不是执行结果。
    fatal = None
    ui = getattr(sc, "unknown_intr", None)
    if ui:
        intno, pc, last_pc, cpsr, sp = ui
        if intno == 3:
            # 文案按**实际向量链**取：pabt 向量 0x0C -> stub 0x3770 -> 0x020B534C 的格式串。
            # 固件这三条文案与向量序号**错位一格**（E46 实测：0x0 的 stub 写 Undefined Instruction、
            # 0x8 的写 Prefech Abort、0xC 的写 Data Abort），所以这里原样报出并加注，不替它"纠正"。
            fatal = {"kind": "prefetch_abort", "pc": pc & 0xFFFFFFFF,
                     "from_pc": last_pc & 0xFFFFFFFF, "mode": cpsr & 0x1F,
                     "firmware_says": "Fatal Error: Data Abort before PC-%08X!" % (pc & 0xFFFFFFFF),
                     "note": "固件 pabt 向量(0x0C) 指向的 stub 文案写的是 Data Abort（三条文案与向量错位一格，见 E46）"}
    return {
        "fatal": fatal,
        "ok": 0x020214FC in st["ms"],
        "mmu": mmu,
        "skipped_sctlr": st["skipped_sctlr"],
        "handoff": value,
        "ins": st["n"],
        "spin": st["spin"],
        "delivered": st["delivered"],
        "reason": reason,
        "final_pc": uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
        "svc": dict(sc.svc),
        "skips": sc.skips,
        "milestones": {a: st["ms"][a] for a in st["ms_order"]},
        "copy_equal": src == dst,
        "hot": st["hot"].most_common(6),
    }


def describe(result):
    "把 boot() 的结果排成几行，供 run_demo 直接打印。"
    lines = []
    if not result.get("ok") and not result.get("milestones"):
        lines.append("第二核：%s" % result.get("reason"))
        return lines
    lines.append("交班字 0x%08X（A9 写、第二核读）；自旋 %d 圈后投递=%s"
                 % (result["handoff"], result["spin"], result["delivered"]))
    for addr, name in MILESTONES:
        if addr in result["milestones"]:
            lines.append("  0x%08X  ins=%-9d %s" % (addr, result["milestones"][addr], name))
    lines.append("共 %d 条；SVC=%r；跳过 %d；末 pc=0x%08X；停因 %r"
                 % (result["ins"], result["svc"], result["skips"],
                    result["final_pc"], result["reason"]))
    f = result.get("fatal")
    if f:
        lines.append("固件致命路径（E46/E47）：prefetch abort @ 0x%08X（来自 0x%08X，mode=0x%02X）"
                     % (f["pc"], f["from_pc"], f["mode"]))
        lines.append("  固件会打印：%r，然后 b . 永久停住（本模拟器不执行该处理器，只如实报告）"
                     % (f["firmware_says"],))
        if f.get("note"):
            lines.append("  注：%s" % f["note"])
    if result.get("mmu") == "off":
        lines.append("MMU：**诊断模式（宿主跳过第 16,480 条的 SCTLR 写，跳过 %d 次）** —— 物理寻址，非真机语义"
                     % result.get("skipped_sctlr", 0))
    else:
        lines.append("MMU：严格模式（第 16,480 条 SCTLR=0x00C5127F 打开 MMU；页表 0x0-0xFFFFF 是 AP=2 仅特权，"
                     "User 模式调 0x3C 会 prefetch abort，真机同）")
    lines.append("16 KiB 拷贝校验：%s" % ("整段字节相等" if result["copy_equal"] else "**不相等**"))
    return lines
