# -*- coding: utf-8 -*-
"""M25 步骤 3（推帧路径）：0x26FEB30 / 0x26FEBAC 及其**真正目标**到底写不写 DPU 的 MMIO。

背景（m25_draw_callers.py 实测）：4 个 draw_string 封装里只有 W0 0x025C9744 有收尾
    bl 0x026FEB30 ; ... pop {..,lr} ; b 0x026FEBAC
W1/W2/W3 直接 pop {..,pc}（无收尾）。

四段：
  A. 静态反汇编 0x26FEB30 / 0x26FEBAC（两个都不到 40 条 —— 如实说明它们本来就是小函数，
     并把"尾跳目标"0x272C628 一并反汇编，它才是真正干活的函数）；
  B. 静态解析每条 store 的目标地址（回溯基址寄存器 ← ldr [pc,#imm] / movw/movt /
     add/sub），分类成 DPU / 其它设备块 / RAM / 不可定；对照 k3ii/devices/dpu.py 的
     BASE / COMMIT_OFF / WINDOWS / UPLOAD / EXPAND 与 k3ii/board/k3ii.json 设备块表；
  C. 2 层被调闭包（BFS over bl 目标）里有没有 MMIO 写 —— 防止"它只是转调别人"；
  D. 动态：复位跑到 3.5M 抓 0x26FEB30 被调用时的**真实参数**，再在固件上下文里直调
     0x26FEB30（拿到单例指针）→ 用它当 r0 直调 0x272C628，hook 全部写，报出写到哪里。

只读镜像；不改 k3ii/、tests/、docs/。
用法：
    python _analysis/m25_draw_present.py            # A+B+C+D
    python _analysis/m25_draw_present.py --static   # 只 A+B+C
"""
import sys, os, time, collections

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import m25_draw_callers as ST          # 只读复用：u32 / dis_range / func_end / split_ops

BASE = 0x02000000
IMG_PATH = os.path.join(HERE, "p0_image.bin")
IMG = ST.IMG
PRESENT_A = 0x026FEB30
PRESENT_B = 0x026FEBAC
DPU_BASE, DPU_SIZE = 0x20800000, 0x30000

# ---- 板级设备块（唯一事实源 k3ii/board/k3ii.json） ----
from k3ii.board import load as load_board
BOARD = load_board("k3ii")


def _hexint(v):
    return int(v, 16) if isinstance(v, str) else int(v)


DEV_BLOCKS = [(d.get("driver", "?"), _hexint(d["base"]), _hexint(d["size"]))
              for d in BOARD.get("devices", [])]

# ---- DPU 模型常量（唯一事实源 k3ii/devices/dpu.py） ----
import k3ii.devices.dpu as DPU


def dev_of(addr):
    for name, base, size in DEV_BLOCKS:
        if base <= addr < base + size:
            return name
    return None


def region_of(addr):
    if DPU_BASE <= addr < DPU_BASE + DPU_SIZE:
        return "dpu"
    d = dev_of(addr)
    if d:
        return d
    if 0x40000000 <= addr < 0xC0000000:
        return "RAM(dram)"
    if 0xC0000000 <= addr < 0xC0010000:
        return "RAM(sram)"
    if BASE <= addr < BASE + 0x100F000:
        return "image(ROM)"
    return "未知/其它"


def dpu_kind(off):
    if off == DPU.COMMIT_OFF:
        return "COMMIT_OFF 提交寄存器（写它=开一帧，H-DPU-2）"
    if off in DPU.IDENT_REGISTERS:
        return "IDENT_REGISTERS 只读 ID/能力寄存器"
    if DPU.UPLOAD_LO <= off < DPU.UPLOAD_HI:
        return "上传捕获窗口 UPLOAD_LO..HI"
    if DPU.EXPAND_LO <= off < DPU.EXPAND_HI:
        return "字节展开窗口 EXPAND_LO..HI"
    for w in DPU.WINDOWS:
        if w <= off < w + 0x1000:
            return "已知上传窗口 +0x%05X" % w
    return "dpu.py 未建模的偏移"


def dis_body(start, limit=0x1000):
    e = ST.func_end(start, limit)
    return start, e, ST.dis_range(start, e)


def follow_veneer(addr, max_hops=4):
    """纯跳板（函数体第一条就是无条件 b）→ 一路跟到真正目标。返回 (目标, 跳板链)。"""
    chain = []
    a = addr
    for _ in range(max_hops):
        w = ST.u32(a)
        if w is None or not ST.is_b_uncond(w):
            break
        imm = w & 0xFFFFFF
        if imm & 0x800000:
            imm -= 0x1000000
        tgt = (a + 8 + imm * 4) & 0xFFFFFFFF
        chain.append((a, tgt))
        a = tgt
    return a, chain


# ---------------------------------------------------------------- 静态解析
def resolve_reg_def(addr, reg, func_start, maxback=48):
    """从 addr 往前找 reg 的最后一次写；返回 (值|None, 依据说明)。"""
    a = addr - 4
    lo = max(func_start, addr - maxback * 4)
    while a >= lo:
        w = ST.u32(a)
        if w is None:
            return None, "越界"
        off = a - BASE
        ins = next(ST.md.disasm(IMG[off:off + 4], a), None)
        if ins is not None and not ins.mnemonic.startswith("."):
            ops = ST.split_ops(ins.op_str)
            if ops:
                d = ST.reg_no(ops[0])
                if d == reg:
                    m = ins.mnemonic
                    if m.startswith("ldr") and len(ops) == 2:
                        mem = ST.parse_mem(ops[1])
                        if mem and mem[0] == 15:
                            lit = (a + 8 + mem[1]) & ~3
                            v = ST.u32(lit)
                            if v is None:
                                return None, "字面量越界"
                            return v, "ldr[pc+%#x]@0x%08X" % (mem[1], lit)
                        if mem:
                            return None, "ldr[r%d,#%#x]（内存取值）" % (mem[0], mem[1])
                    if m in ("movw", "movt") and len(ops) == 2:
                        imm = ST.parse_imm(ops[1])
                        if imm is None:
                            return None, m
                        if m == "movt":
                            return (imm << 16) & 0xFFFFFFFF, "movt #%#x" % imm
                        return imm & 0xFFFF, "movw #%#x" % imm
                    if m in ("add", "sub") and len(ops) >= 3:
                        imm = ST.parse_imm(ops[2])
                        b = ST.reg_no(ops[1])
                        if b is not None and imm is not None and b != reg:
                            v, why = resolve_reg_def(a, b, func_start)
                            if v is not None:
                                v2 = (v + (imm if m == "add" else -imm)) & 0xFFFFFFFF
                                return v2, "%s(%s,%s%#x)" % (m, why,
                                                             "+" if m == "add" else "-", imm)
                            return None, "add 基址不可定"
                    return None, "被 %s 重写" % m
        a -= 4
    return None, "窗口内无定义（来自参数/调用者）"


def analyze_stores(func_start, func_end_addr, insns):
    """把函数体里每条 store 的 (基址+偏移) 解出来并分类。"""
    rows = []
    for ins in insns:
        if ins.mnemonic.startswith("."):
            continue
        m = ins.mnemonic
        if not m.startswith("str"):
            continue
        ops = ST.split_ops(ins.op_str)
        if not ops:
            continue
        mem = ST.parse_mem(ops[-1])
        if mem is None:
            continue
        b, off = mem
        if b == 13:
            continue                                   # 栈写，不算 MMIO
        if b == 15:
            rows.append((ins.address, (ins.address + 8 + off) & 0xFFFFFFFF, 4,
                         "pc 相对", None))
            continue
        v, why = resolve_reg_def(ins.address, b, func_start)
        if v is None:
            rows.append((ins.address, None, 4, why, None))
            continue
        tgt = (v + off) & 0xFFFFFFFF
        rows.append((ins.address, tgt, 4, why, region_of(tgt)))
    return rows


def bl_targets(insns):
    out = []
    for ins in insns:
        if ins.mnemonic not in ("bl", "blx"):
            continue
        ops = ST.split_ops(ins.op_str)
        tgt = ST.parse_imm(ops[0]) if ops and ops[0].startswith("#") else None
        out.append((ins.address, tgt, ins.op_str))
    return out


def closure_mmio(root, depth=2, max_funcs=400):
    """BFS over bl 目标（depth 层）；返回每个被扫描函数的 store 分类汇总。"""
    seen = set()
    frontier = [root]
    per_func = []
    for layer in range(depth + 1):
        nxt = []
        for f in frontier:
            if f in seen or len(seen) >= max_funcs:
                continue
            seen.add(f)
            s, e, ins = dis_body(f, 0x1000)
            rows = analyze_stores(s, e, ins)
            devs = collections.Counter(
                ("RAM/dram" if r[4] == "RAM(dram)" else
                 "RAM/sram" if r[4] == "RAM(sram)" else
                 "不可定" if r[4] is None else r[4]) for r in rows)
            for a, tgt, txt in bl_targets(ins):
                if tgt is not None and tgt not in seen:
                    nxt.append(tgt)
            per_func.append((layer, f, len(ins), len(rows), dict(devs)))
        frontier = nxt
        if not frontier:
            break
    return per_func


def print_dis(title, start, end, insns):
    print("\n" + "=" * 78)
    print("%s  0x%08X..0x%08X（%d 条指令）" % (title, start, end, len(insns)))
    print("=" * 78)
    for ins in insns:
        if ins.mnemonic.startswith("."):
            print("  0x%08X  %s" % (ins.address, ins.op_str))
            continue
        note = ""
        ops = ST.split_ops(ins.op_str)
        if ins.mnemonic in ("add", "sub") and len(ops) >= 3 and ST.reg_no(ops[1]) == 15:
            imm = ST.parse_imm(ops[2])
            if imm is not None:
                tgt = ins.address + 8 + (imm if ins.mnemonic == "add" else -imm)
                txt, enc = ST.decode_any(tgt)
                note = "  ; -> 0x%08X" % tgt + (("  %r" % txt) if txt else "")
        elif ins.mnemonic.startswith("ldr") and len(ops) == 2:
            mem = ST.parse_mem(ops[1])
            if mem and mem[0] == 15:
                lit = (ins.address + 8 + mem[1]) & ~3
                v = ST.u32(lit)
                note = "  ; [0x%08X]=0x%08X（%s）" % (lit, v, region_of(v) if v else "?")
        elif ins.mnemonic.startswith("str") and ops:
            mem = ST.parse_mem(ops[-1])
            if mem and mem[0] != 13:
                v, why = resolve_reg_def(ins.address, mem[0], start)
                if v is not None:
                    tgt = (v + mem[1]) & 0xFFFFFFFF
                    note = "  ; -> 0x%08X（%s）" % (tgt, region_of(tgt))
        print("  0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, note))


# ------------------------------------------------------------------ 动态
SCRATCH = 0x50100000
STUB = SCRATCH + 0x40


def direct_call(cpu, fn, r0=0, r1=0, r2=0, r3=0, limit=400_000):
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
    from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                   UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR,
                                   UC_ARM_REG_CPSR, UC_ARM_REG_PC)
    uc = cpu.mu
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
            UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR)
    saved = [uc.reg_read(r) for r in regs]
    hit = {"ok": False}
    writes = []

    def on_code(u, address, size, user):
        if address == STUB:
            hit["ok"] = True
            u.emu_stop()

    def on_write(u, access, address, size, value, user):
        writes.append((address, size, value if value is not None else 0,
                       u.reg_read(UC_ARM_REG_PC)))

    hc = uc.hook_add(UC_HOOK_CODE, on_code)
    hw = uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
    timer0 = cpu.timer_enable
    cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
    cpu.timer_enable = False
    cpu._pending_irq = None
    cpu._irq_due = False
    cpu._due_irq = None
    cpu._wfi_resume = None
    uc.reg_write(UC_ARM_REG_CPSR, (cpsr0 & ~0x1F) | 0x13 | 0xC0)
    try:
        uc.ctl_flush_tb()
    except Exception:
        pass
    uc.reg_write(UC_ARM_REG_LR, STUB)
    for reg, val in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3),
                        (r0, r1, r2, r3)):
        uc.reg_write(reg, val)
    ins0 = cpu.ins
    t0 = time.time()
    err = ""
    try:
        cpu.run(entry=fn, max_ins=ins0 + limit)
    except UcError as exc:
        err = str(exc)
    secs = time.time() - t0
    ret = uc.reg_read(UC_ARM_REG_R0) if hit["ok"] else None
    used = cpu.ins - ins0
    for reg, val in zip(regs, saved):
        uc.reg_write(reg, val)
    cpu.timer_enable = timer0
    uc.hook_del(hc)
    uc.hook_del(hw)
    cpu._stop_reason = ""
    if err:
        print("      （直调期间 UcError：%s）" % err)
    return ret, used, secs, writes


def capture_call_args():
    """复位跑到 3.5M，抓 0x26FEB30 每次被调用时的 r0..r3 / lr / sp。"""
    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                   UC_ARM_REG_R3, UC_ARM_REG_LR, UC_ARM_REG_SP)
    from k3ii.engine.cpu import Cpu
    cpu = Cpu(open(IMG_PATH, "rb").read())
    got = []

    def on_code(uc, address, size, user):
        if address == PRESENT_A:
            got.append({"ins": cpu.ins,
                        "r0": uc.reg_read(UC_ARM_REG_R0),
                        "r1": uc.reg_read(UC_ARM_REG_R1),
                        "r2": uc.reg_read(UC_ARM_REG_R2),
                        "r3": uc.reg_read(UC_ARM_REG_R3),
                        "lr": uc.reg_read(UC_ARM_REG_LR),
                        "sp": uc.reg_read(UC_ARM_REG_SP)})

    cpu.mu.hook_add(UC_HOOK_CODE, on_code)
    t0 = time.time()
    cpu.run(entry=ST.BASE + 0x200, max_ins=3_500_000)
    return cpu, got, time.time() - t0


def main():
    static_only = "--static" in sys.argv
    print("镜像 %d B @0x%08X" % (len(IMG), BASE))
    print("DPU 模型（k3ii/devices/dpu.py）：BASE=0x%08X SIZE=0x%X COMMIT_OFF=0x%X "
          "UPLOAD=0x%X..0x%X EXPAND=0x%X..0x%X WINDOWS=%s"
          % (DPU.BASE, DPU.SIZE, DPU.COMMIT_OFF, DPU.UPLOAD_LO, DPU.UPLOAD_HI,
             DPU.EXPAND_LO, DPU.EXPAND_HI,
             " ".join("+0x%05X" % w for w in DPU.WINDOWS)))
    print("板级设备块 %d 个（k3ii/board/k3ii.json）" % len(DEV_BLOCKS))

    sa, ea, ins_a = dis_body(PRESENT_A)
    sb, eb, ins_b = dis_body(PRESENT_B)
    real_b, chain_b = follow_veneer(PRESENT_B)
    print_dis("A. present A", sa, ea, ins_a)
    print_dis("A. present B（W0 尾跳目标）", sb, eb, ins_b)
    print("  present B 是跳板：%s → 真正目标 0x%08X"
          % (" ".join("0x%08X->0x%08X" % c for c in chain_b) if chain_b else "（没有 b 跳板）",
             real_b))
    if chain_b:
        s3, e3, ins3 = dis_body(real_b, 0x1800)
        print_dis("A. present B 的真正目标", s3, e3, ins3)

    # ---------------- B：逐个函数的 store 解析 ----------------
    targets = [("present A", sa, ea, ins_a)]
    if chain_b:
        targets.append(("present B 的真目标", s3, e3, ins3))
    for tag, s, e, ins in targets:
        rows = analyze_stores(s, e, ins)
        print("\n--- B. %s 的 store 解析：%d 条 store ---" % (tag, len(rows)))
        kinds = collections.Counter()
        for a, tgt, size, why, reg in rows:
            if tgt is None:
                kinds["不可定"] += 1
                print("  0x%08X  str -> 不可定（%s）" % (a, why))
                continue
            kinds[reg] += 1
            extra = ""
            if reg == "dpu":
                extra = "   ← DPU 偏移 +0x%03X：%s" % (tgt - DPU_BASE, dpu_kind(tgt - DPU_BASE))
            print("  0x%08X  str -> 0x%08X  区域=%s  %s%s" % (a, tgt, reg, why, extra))
        print("  分类小计：%s" % dict(kinds))

    # ---------------- C：2 层闭包有没有 MMIO 写 ----------------
    print("\n--- C. 2 层被调闭包（BFS over bl），只看有没有写设备 ---")
    roots = [("0x%08X present A" % PRESENT_A, PRESENT_A)]
    if chain_b:
        roots.append(("0x%08X present B 真目标" % real_b, real_b))
    for label, root in roots:
        per = closure_mmio(root, depth=2)
        tot = collections.Counter()
        zero = 0
        for layer, f, nins, nstores, devs in per:
            for k, v in devs.items():
                tot[k] += v
            if not any(k not in ("RAM/dram", "RAM/sram", "不可定") for k in devs):
                zero += 1
        print("\n  根 %s：扫描 %d 个函数，其中 %d 个**没有写任何设备块**"
              % (label, len(per), zero))
        print("    store 目标分类合计：%s" % (dict(tot) if tot else "{}"))
        for layer, f, nins, nstores, devs in per:
            if nstores:
                print("    L%d 0x%08X：%d 条 store，目标 %s" % (layer, f, nstores, devs))

    # ---------------- E：BL 调用计数（通用工具 vs 专用入口） ----------------
    print("\n--- E. BL 调用计数（全镜像字级扫描） ---")
    cg = ST.build_callgraph()
    for addr, label in ((PRESENT_A, "present A（单例 getter）"),
                        (real_b, "present B 真目标（D-cache 清）"),
                        (0x024F4D14, "显示上传函数（docs §29 唯一推帧入口）"),
                        (0x024F4D40, "上传循环体（docs §20.3）"),
                        (0x024F366C, "上传函数的上游 1"),
                        (0x024F4414, "上传函数的上游 2"),
                        (0x026FEBAC, "present B 跳板 0x026FEBAC")):
        sites = cg.get(addr, [])
        funcs = collections.Counter()
        for a, kind in sites:
            fs, _ = ST.func_start(a)
            funcs[fs] += 1
        lits = ST.literal_sites(addr)
        print("  0x%08X %-34s BL %4d 次 / %3d 个函数；地址字面量 %d 处；前 6：%s"
              % (addr, label, len(sites), len(funcs), len(lits),
                 " ".join("0x%08X(x%d)" % kv for kv in funcs.most_common(6))))

    if static_only:
        return

    # ---------------- D：动态 ----------------
    print("\n" + "=" * 78)
    print("D. 动态：抓真实参数 + 固件上下文直调")
    print("=" * 78)
    cpu, got, secs = capture_call_args()
    print("复位跑到 ins=%d（%.1fs）；0x%08X 被调用 %d 次"
          % (cpu.ins, secs, PRESENT_A, len(got)))
    for i, g in enumerate(got):
        fs, _ = ST.func_start(g["lr"])
        print("  #%d ins=%d r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X lr=0x%08X(函数 0x%08X)"
              % (i, g["ins"], g["r0"], g["r1"], g["r2"], g["r3"], g["lr"], fs or 0))

    def show(tag, writes, ret, used, secs):
        print("    %s：返回 r0=%s，执行 %d 条，%.3fs，捕获写 %d 条"
              % (tag, ("0x%08X" % ret) if ret is not None else "**没回到返桩**",
                 used, secs, len(writes)))
        if not writes:
            print("      **一次 memory write 都没有**")
            return
        by = collections.Counter(region_of(a) for a, s, v, p in writes)
        print("      写按区域：%s" % dict(by))
        dpu = [(a, s, v, p) for (a, s, v, p) in writes
               if DPU_BASE <= a < DPU_BASE + DPU_SIZE]
        print("      DPU 写：%d 次%s"
              % (len(dpu), ("  %s" % [(hex(a), s, hex(v), hex(p), dpu_kind(a - DPU_BASE))
                                     for a, s, v, p in dpu[:12]]) if dpu else "  ← **不写 DPU**"))
        dev = [(a, s, v, p) for (a, s, v, p) in writes
               if region_of(a) not in ("RAM(dram)", "RAM(sram)", "dpu")]
        print("      其它设备写：%d 次  %s"
              % (len(dev), [(hex(a), region_of(a), hex(v), hex(p)) for a, s, v, p in dev[:8]]))
        ram = [(a, s, v, p) for (a, s, v, p) in writes
               if region_of(a) in ("RAM(dram)", "RAM(sram)")]
        print("      RAM 写 %d 次；前 8 条：%s"
              % (len(ram), [(hex(a), s, hex(v), hex(p)) for a, s, v, p in ram[:8]]))

    args = ((got[0]["r0"], got[0]["r1"], got[0]["r2"], got[0]["r3"])
            if got else (0, 0, 0, 0))
    print("\n  直调 present A 0x%08X（真实参数 r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X）"
          % (PRESENT_A, args[0], args[1], args[2], args[3]))
    ret_a, used, secs, writes = direct_call(cpu, PRESENT_A, *args)
    show("present A", writes, ret_a, used, secs)
    print("    → present A 返回 0x%s（这是它一次性初始化的那个单例指针）"
          % (("%08X" % ret_a) if ret_a is not None else "?"))
    print("\n  直调 present B 的 4 字节跳板 0x%08X 与真目标 0x%08X"
          % (PRESENT_B, real_b))
    for tag, fn, a0 in (("跳板 0x%08X" % PRESENT_B, PRESENT_B, 0),
                        ("真目标 0x%08X" % real_b, real_b, ret_a or 0)):
        print("\n  → 直调 %s（r0=0x%08X）" % (tag, a0))
        ret, used, secs, writes = direct_call(cpu, fn, a0)
        show(tag, writes, ret, used, secs)


if __name__ == "__main__":
    main()
