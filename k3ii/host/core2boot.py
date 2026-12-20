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
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SPSR)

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

# 【2026-12-13 18:1x 实测；2026-12-14 E53；2026-12-15 E54 更正】第 16,480 条：0x020B4D44 用 mcr p15,0,r1,c1,c0,0 把 SCTLR
# 写成 0x00C5127F（M=1 ⇒ 打开 MMU；TTBR 在 0x020B4CD0 写成 0x40000000；DACR 在 0x020B4CD4..4D18 写成 0x5555FFFF）。
# 【E54】ARMv7 short-descriptor（Linux hwdef）：bit4=XN；bits[11:10]=AP（1=UNO_SRW 特权仅，2=URO_SRW 用户只读/特权读写，
# 3=URW_SRW 全权）；bits[8:5]=domain。DACR=0x5555FFFF ⇒ dom0-7=manager（跳过 AP/XN 检查）、dom8-15=client。
# 低 1MB 描述符 0x912 = dom8(client) + AP=2(用户只读/特权读写) + XN=1；第 418,334 条它调 0x0100F3A8 -> b 0x3C，
# **取指只被 XN=1 拒绝**（0x902=AP2 XN0 在 User 模式能取指 0x3C；AP=2 不挡 User 取指；Unicorn 也判 AP：0x502 AP1 XN0
# 在 User 被拒）。其余段（ITCM/SRAM/ROM/DRAM）= dom0 manager ⇒ AP/XN 被跳过，MMU 开后 ROM 仍可执行（符合 ARM 语义）。
# 真机上 XN=1 同样足以致命（任何模式）→「真机同样 fault」不变；**唯一阻塞是 XN=1**。
# 旧说法「AP=2 仅特权」「模拟器只看 XN」「真机两条都阻止」「清 XN 顺带放松 AP / 边界 15」均已被 E54 作废
# （见 _analysis/m41_report.md 与 m41_armv7_perms.py）。
# "off" 是**明确标注的诊断模式**：跳过这次 SCTLR 写（等价于本模拟器让第二核保持物理寻址），
# 这样它能继续跑（实测 2,000,000 条、零非 SVC 异常、走通 thunk -> 0x3C -> 0x40 -> 代码 SRAM）。
# 详见 _analysis/m25_core1_report.md §6 与 m27a_sctlr.py / m27b_pagetable.py。
SCTLR_WRITE = 0x020B4D44    # mcr p15,0,r1,c1,c0,0
SCTLR_NEXT = 0x020B4D48     # bx lr（跳过写）
MMU_MODES = ("strict", "off")

# 【E54 · 2026-12-15】固件第二核的权限常量与解码器（与 Linux arch/arm/include/asm/pgtable-2level-hwdef.h、
# QEMU target/arm/ptw.c get_phys_addr_v6 对齐；实测见 _analysis/m41_armv7_perms.py / m41_report.md）。
DACR_VALUE = 0x5555FFFF     # 0x020B4CD4..4D18 的 OR 序列：dom0-7 manager(0b11)、dom8-15 client(0b01)
L1_LOW_DESC = 0x00000912    # L1[0]：VA 0x0-0xFFFFF，dom8(client) + AP=2(用户只读) + XN=1
AP_NAMES = {0: "no-access", 1: "UNO_SRW(特权仅)", 2: "URO_SRW(用户只读)", 3: "URW_SRW(全权)"}
_DACR_NAMES = {0: "no-access", 1: "client", 2: "reserved", 3: "manager"}


def decode_dacr(value=DACR_VALUE):
    """把 DACR 解成 16 个 domain 的访问控制（0=no-access / 1=client / 2=reserved / 3=manager）。"""
    return [_DACR_NAMES[(value >> (d * 2)) & 3] for d in range(16)]


def decode_section(desc):
    """解码 ARMv7 short-descriptor 一级「段」描述符（1MB section，desc & 3 == 2）。

    返回 dict：type/is_section/pa/ap/ap_name/xn/domain/domain_mode/tex/cacheable/bufferable。
    domain_mode 按固件实际 DACR=0x5555FFFF 给出（dom0-7 manager / dom8-15 client）。
    """
    typ = desc & 3
    ap = (desc >> 10) & 3
    dom = (desc >> 5) & 0xF
    return {
        "type": typ, "is_section": typ == 2,
        "pa": desc & 0xFFF00000,
        "ap": ap, "ap_name": AP_NAMES.get(ap, "?"),
        "xn": (desc >> 4) & 1,
        "domain": dom, "domain_mode": _DACR_NAMES[(DACR_VALUE >> (dom * 2)) & 3],
        "tex": (desc >> 12) & 7,
        "cacheable": (desc >> 3) & 1, "bufferable": (desc >> 2) & 1,
    }


def describe_l1_low():
    """低 1MB 段描述符 0x912 的一行解码（供 --core2 报告与测试用；E54）。"""
    d = decode_section(L1_LOW_DESC)
    return ("页表 L1[0]=0x%08X：段 PA=0x%08X AP=%d(%s) XN=%d dom=%d(%s)；DACR=0x%08X（dom0-7 manager / dom8-15 client）"
            % (L1_LOW_DESC, d["pa"], d["ap"], d["ap_name"], d["xn"], d["domain"], d["domain_mode"], DACR_VALUE))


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


def boot(host_cpu, max_ins=600_000, chunk=100_000, deliver_iter=2, mmu="strict",
         fatal_exec=False, svc_mode="direct"):
    """按协议启动第二核，返回一份可打印/可断言的结果字典。

    mmu="strict"（默认）：完全照固件语义跑 —— 它会在第 16,480 条打开 MMU，
        之后 User 模式取 XN=1 的 client 页（低 1MB）会 prefetch abort（真机同）。
        【E54】0x912 = dom8(client) + AP=2(用户只读/特权读写) + XN=1；**阻塞唯一是 XN=1**，
        AP=2 不挡 User 取指（0x902=AP2 XN0 在 User 模式能取指；真机同样）；
        其余段（ITCM/SRAM/ROM/DRAM）= dom0 manager ⇒ AP/XN 被跳过，MMU 开后 ROM 仍可执行。
    mmu="off"：诊断模式 —— 跳过那次 SCTLR 写，第二核保持物理寻址，
        可以越过 418,334 那条路径继续跑（实测 2,000,000 条、零非 SVC 异常）。

    fatal_exec=True（只在 strict 下有效，2026-12-14 新增；E54 更正权限说明）：
        第一次 prefetch abort 时按 ARM 语义把异常投递到第二核自己的向量
        （0x0C -> 0x3764），**真的执行固件的致命处理器**，并捕获它打印的原文。
        两次显式标注的宿主辅助（只改运行期内存，不动镜像）：
          1) 清 L1[0] 的 XN 位（0x912 -> 0x902）：低 1MB 是 client dom8 + AP=2 + XN=1；
             XN=1 是 0x3C 取指失败的**唯一**阻塞（AP=2 允许用户读/取指，不挡）；
             清 XN 是单一权限位改动、**不涉及 AP**（E54 更正：旧说「顺带放松 AP /
             边界 15」作废；真机上 XN=1 同样致命，MMU 开后向量区 XN=1 → 异常双重故障锁死，边界 10 仍成立）；
          2) 补 USIO 0x3008005D 的 TX-ready 位：这颗芯片没建模，不补会卡在轮询。
        实测输出 "C Core Prefech Abort before PC-00000040!\r\n"，随后停在
        0x376C 的 b .（E48；文案与 PC 值按执行结果更正了 E46/E47 的旧说法）。
    """
    if mmu not in MMU_MODES:
        raise ValueError("mmu 只能是 %r，收到 %r" % (MMU_MODES, mmu))
    if fatal_exec and mmu != "strict":
        raise ValueError("fatal_exec 只支持 mmu='strict'（诊断模式不经过 pabt 路径）")
    if svc_mode not in ("direct", "firmware"):
        raise ValueError("svc_mode 只能是 ('direct', 'firmware')，收到 %r" % (svc_mode,))
    if svc_mode == "firmware" and mmu != "strict":
        raise ValueError("svc_mode='firmware' 只支持 mmu='strict'（本模式要复现真机的向量取指条件）")
    value = host_handoff(host_cpu)
    if value is None:
        return {"ok": False, "reason": "宿主没有写出交班字", "milestones": {}}

    sc = SC2.SecondCore(host_cpu, entry=ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "skipped_sctlr": 0,
          "ms": {}, "ms_order": [], "hot": collections.Counter()}
    # 【E48】fatal_exec：投递 + 捕获固件致命处理器的真实输出
    LOOP_PC = 0x0000376C          # pabt 处理器末尾的 b .
    UART_DATA = 0x30080054        # USIO 通道 2 数据（半字）
    UART_READY = 0x3008005D       # USIO 通道 2 状态；bit2=TX ready
    fx = {"on": bool(fatal_exec), "done": False, "delivered": False,
          "text": "", "uart": [], "loop_pc": None, "post_ins": 0,
          "assists": [], "fault": None, "visits": 0, "entry_cpsr": None}
    # 【E52】svc_mode="firmware"：让 SVC 走固件自己的向量（0x08 -> 0x377C），
    # 并补两条运行期语义（清页表 XN 位 / 补 CP15 c7 的"维护已完成"）。
    SVC_VECTOR = 0x00000008
    SVC_HANDLER = 0x0000377C
    SVC_DISPATCH = 0x020B4EC4
    WAIT_LOOPS = (0x381C, 0x3834)
    Z_BIT = 0x40000000
    sv = {"on": svc_mode == "firmware", "redirected": 0, "handler_hits": 0,
          "dispatch_hits": 0, "waits": collections.Counter(), "xn_cleared": False,
          "copy_equal": None, "entry_cpsr": None, "entry_spsr": None}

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
        if fx["on"] and fx["delivered"]:
            fx["post_ins"] += 1
            # 打印路径每轮都轮询 TX-ready；补的硬件位要一直保持"就绪"
            if 0x020275A0 <= address <= 0x020275C4:
                try:
                    u.mem_write(UART_READY, b"\x04")
                except Exception:
                    pass
            if address == LOOP_PC:
                fx["visits"] += 1
                if fx["visits"] >= 60:
                    fx["loop_pc"] = LOOP_PC
                    fx["done"] = True
                    u.emu_stop()
            elif fx["post_ins"] >= 20_000:
                fx["done"] = True
                u.emu_stop()
        if sv["on"]:
            if address == SCTLR_NEXT and not sv["xn_cleared"]:
                # 与 fatal_exec 同理：16 KiB 拷贝的目的地就是页表，校验必须在打补丁之前取
                try:
                    sv["copy_equal"] = (bytes(u.mem_read(COPY_SRC, COPY_BYTES))
                                        == bytes(u.mem_read(COPY_DST, COPY_BYTES)))
                except Exception:
                    sv["copy_equal"] = None
                e0 = _u32(u, 0x40000000)
                if e0 is not None:
                    u.mem_write(0x40000000, (e0 & ~0x10).to_bytes(4, "little"))
                    sv["xn_cleared"] = True
            elif address in WAIT_LOOPS:
                u.reg_write(UC_ARM_REG_CPSR, u.reg_read(UC_ARM_REG_CPSR) | Z_BIT)
                u.reg_write(UC_ARM_REG_PC, address + 4)
                sv["waits"][address] += 1
            elif address == SVC_HANDLER:
                sv["handler_hits"] += 1
            elif address == SVC_DISPATCH:
                sv["dispatch_hits"] += 1

    def on_intr(u, intno, user):
        "把第一次 prefetch abort 按 ARM 语义投递给第二核自己的向量（仅 fatal_exec）。"
        if not fx["on"] or fx["delivered"] or intno != 3:
            return
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
        e0 = _u32(u, 0x40000000)
        if e0 is None:
            return
        # 16 KiB 拷贝校验必须在**打补丁之前**取：拷贝目标 0x40000000 就是页表本身
        try:
            fx["copy_equal"] = (bytes(u.mem_read(COPY_SRC, COPY_BYTES))
                                == bytes(u.mem_read(COPY_DST, COPY_BYTES)))
        except Exception:
            fx["copy_equal"] = None
        e1 = e0 & ~0x10                       # 辅助 1：清 XN（运行期内存，不动镜像）
        u.mem_write(0x40000000, e1.to_bytes(4, "little"))
        u.mem_write(UART_READY, b"\x04")      # 辅助 2：补 TX-ready
        # E55-5 更正（2026-12-16）：pabt 入口掩码按 QEMU v8.2.0 helper.c:10850–10858 是 CPSR_A|CPSR_I（0x180），
        # F 保留旧值（不是旧写的 |0xC0 = I+F）。旧 CPSR=0x20000010 → 新 CPSR=0x20000197。
        new_cpsr = (cpsr & ~0x1F) | 0x17 | 0x180
        u.reg_write(UC_ARM_REG_CPSR, new_cpsr)
        fx["entry_cpsr"] = new_cpsr
        try:
            u.reg_write(UC_ARM_REG_SPSR, cpsr)
        except Exception:
            pass
        u.reg_write(UC_ARM_REG_LR, (pc + 4) & 0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_PC, 0x0000000C)   # 真实向量入口：ldr pc,[pc,#0x18] -> 0x3764
        fx["delivered"] = True
        fx["fault"] = {"pc": pc, "cpsr": cpsr}
        fx["assists"] = [
            "L1[0] 0x%08X -> 0x%08X（清 XN 位；只改运行期内存；E54：只改 XN、AP 仍为 2，不涉及 AP）" % (e0, e1),
            "USIO 0x%08X <- 0x04（补 TX-ready；芯片未建模）" % UART_READY,
            "投递：CPSR=0x%08X abort 模式（A=1,I=1,F 保留）、SPSR=0x%08X、LR=0x%08X、PC=0x0C"
            % (new_cpsr, cpsr, (pc + 4) & 0xFFFFFFFF),
        ]

    if fx["on"]:
        def on_uart(u, access, address, size, val, user):
            if fx["delivered"]:
                fx["uart"].append(val & 0xFF)

        uc.hook_add(UC_HOOK_MEM_WRITE, on_uart, 1, 0, UART_DATA, UART_DATA + 2)
        uc.hook_add(UC_HOOK_INTR, on_intr)
    if sv["on"]:
        def on_svc_intr(u, intno, user):
            "把 SVC 改投到固件自己的向量入口（engine 的 lr_pc 分支已写好 CPSR/SPSR/LR）。"
            if intno != 2:
                return
            if sv.get("entry_cpsr") is None:
                sv["entry_cpsr"] = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
                sv["entry_spsr"] = u.reg_read(UC_ARM_REG_SPSR) & 0xFFFFFFFF
            u.reg_write(UC_ARM_REG_PC, SVC_VECTOR)
            sv["redirected"] += 1

        uc.hook_add(UC_HOOK_INTR, on_svc_intr)

    uc.hook_add(UC_HOOK_CODE, on_code)
    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, ENTRY)
    sc.pc = ENTRY
    reason = "count"
    while st["n"] < max_ins:
        r = sc.run(max_ins=chunk, timeout_s=60.0)
        if fx["done"]:
            reason = "fatal-exec"
            break
        if r["reason"] != "count":
            reason = r["reason"]
            break
        if r["guard"]:
            reason = "pc-guard"
            break

    src = bytes(uc.mem_read(COPY_SRC, COPY_BYTES))
    dst = bytes(uc.mem_read(COPY_DST, COPY_BYTES))
    copy_equal = (src == dst)
    if fx["on"] and fx["copy_equal"] is not None:
        # fatal_exec 会改页表首字（0x40000000 正是 16 KiB 拷贝的目的地），所以用补丁前的结论
        copy_equal = fx["copy_equal"]
    elif sv["on"] and sv.get("copy_equal") is not None:
        # svc_mode="firmware" 同样会改页表首字（清 XN），同上
        copy_equal = sv["copy_equal"]
    # 【E46/E48；E54 更正】固件把 pabt 设计成「打印 + b . 死循环」；
    # 默认严格模式只如实报告「固件会说什么」，不执行处理器（fatal_exec=True 才按 ARM 语义投递并执行）。
    # 【E54】0x3C 取指失败的阻塞是低 1MB 段 XN=1（client dom8）；AP=2 是用户只读/特权读写、不挡取指。
    fatal = None
    ui = getattr(sc, "unknown_intr", None)
    if ui:
        intno, pc, last_pc, cpsr, sp = ui
        if intno == 3:
            # 【2026-12-14 E48 更正】文案与向量**没有错位**：
            #   pabt 向量 0x0C -> 0x3764 -> bl 0x0100F7F8 -> 0x020B5278
            #   -> 格式串 0x020B5320 = "C Core Prefech Abort before PC-%08X!\n"
            # 固件打印的是 LR（= 故障地址 + 4），不是故障地址本身；"Prefech" 是它自己的拼写。
            lr = (pc + 4) & 0xFFFFFFFF
            fatal = {"kind": "prefetch_abort", "pc": pc & 0xFFFFFFFF,
                     "from_pc": last_pc & 0xFFFFFFFF, "mode": cpsr & 0x1F,
                     "firmware_says": "C Core Prefech Abort before PC-%08X!\r\n" % lr,
                     "firmware_string": "C Core Prefech Abort before PC-%08X!\\n",
                     "note": "固件原文如此（Prefech 是它自己的拼写）；打印值是 LR=pabt+4=%08X。"
                             "E46 旧说法（Fatal Error / 文案错位一格）已被 E48 执行证据更正。" % lr}
    fexec_res = None
    if fx["on"]:
        fexec_res = {
            "text": "".join(chr(c) for c in fx["uart"]),
            "uart_writes": len(fx["uart"]),
            "loop_pc": fx["loop_pc"],
            "post_ins": fx["post_ins"],
            "assists": fx["assists"],
            "entry_cpsr": fx.get("entry_cpsr"),
            "entry": "0x0C -> 0x3764 -> bl 0x0100F7F8 -> 0x020B5278（格式串）-> b 0x376C",
        }
    sv_res = None
    if sv["on"]:
        sv_res = {
            "redirected": sv["redirected"],
            "handler_hits": sv["handler_hits"],
            "dispatch_hits": sv["dispatch_hits"],
            "waits": {("0x%04X" % k): v for k, v in sv["waits"].items()},
            "xn_cleared": sv["xn_cleared"],
            "entry_cpsr": sv.get("entry_cpsr"),
            "entry_spsr": sv.get("entry_spsr"),
            "assists": [
                "L1[0] 的 XN 位：运行期清掉（镜像零改动；E54：只改 XN、AP 仍为 2，不涉及 AP）",
                "CP15 c7 维护：0x381C / 0x3834 的等待循环按「已完成」处理（真实耗时未建模）",
            ],
            "entry": "0x08 -> 0x377C -> 0x38F8/跳转表 -> 0x0100F800 -> 0x020B4EC4",
        }
    return {
        "fatal": fatal,
        "fatal_exec": fexec_res,
        "svc_firmware": sv_res,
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
        "copy_equal": copy_equal,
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
        lines.append("固件致命路径（E46/E48）：prefetch abort @ 0x%08X（来自 0x%08X，mode=0x%02X）"
                     % (f["pc"], f["from_pc"], f["mode"]))
        lines.append("  固件自己的处理器会打印：%r，然后 b . 永久停住"
                     % (f["firmware_says"],))
        if f.get("note"):
            lines.append("  注：%s" % f["note"])
    fe = result.get("fatal_exec")
    if fe:
        lines.append("")
        lines.append("【E48 实测】把 pabt 投递给固件自己的向量后，处理器真的执行了：")
        lines.append("  路径：%s" % fe["entry"])
        lines.append("  固件实际输出（经补建的 UART ready 位捕获）：%r" % (fe["text"],))
        lines.append("  写 UART %d 次；投递后执行 %d 条；最后停在 0x%08X 的 b ."
                     % (fe["uart_writes"], fe["post_ins"], fe.get("loop_pc") or 0))
        for a in fe.get("assists") or ():
            lines.append("  宿主辅助：%s" % a)
        lines.append("  说明：两次宿主辅助都只改运行期内存（页表 XN 位、UART ready 位），"
                     "镜像零改动；默认 --core2 不会执行该处理器，只如实报告。")
    sv = result.get("svc_firmware")
    if sv:
        lines.append("")
        lines.append("【E52】SVC 走固件自己的向量（0x08 -> 0x377C）：")
        lines.append("  重定向 %d 次；固件 SVC 入口命中 %d；共享分派器命中 %d；等待循环补语义 %r"
                     % (sv["redirected"], sv["handler_hits"], sv["dispatch_hits"], sv["waits"]))
        lines.append("  路径：%s；XN 已清=%s" % (sv["entry"], sv["xn_cleared"]))
        for a in sv.get("assists") or ():
            lines.append("  宿主辅助：%s" % a)
        lines.append("  结论：直投不是语义必需（里程碑与直投一致）；但真机 cache 维护会真的耗时，"
                     "本模拟器是「立即完成」→ 分派语义等价、时序不等价。")
    if result.get("mmu") == "off":
        lines.append("MMU：**诊断模式（宿主跳过第 16,480 条的 SCTLR 写，跳过 %d 次）** —— 物理寻址，非真机语义"
                     % result.get("skipped_sctlr", 0))
    else:
        lines.append("MMU：严格模式（第 16,480 条 SCTLR=0x00C5127F 打开 MMU；%s）" % describe_l1_low())
        lines.append("  0x3C 取指失败只由 XN=1 挡住（client dom8；唯一阻塞是 XN=1）；AP=2 是用户只读/特权读写、不挡取指；"
                     "真机同样因 XN=1 fault（E54 更正 E37–E39/E53；边界 15 作废）")
    lines.append("16 KiB 拷贝校验：%s" % ("整段字节相等" if result["copy_equal"] else "**不相等**"))
    return lines
