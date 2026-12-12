# -*- coding: utf-8 -*-
"""M24：让第二核按固件自己的协议启动（不补丁、不伪造；只按硬件语义建模）。

协议（m23 实测）：
    0x02000200 复位入口
      -> 写 0xFFFFFFFF 到 0xC0001FFC
      -> mrc p15,0,r0,c0,c0,0 (MIDR)；MIDR&0xFFF0 与 0x0000C090(Cortex-A9) 比较
      -> 不等 = "我不是 A9" -> 0x02000420 自旋等 0xC0001FFC 变成 0xA55A5AA5
      -> 相等 -> 0x02000434 ldr r0,=0x02020100 ; bx r0
    0x02020100 第二核主体：清 SCTLR.B -> 判交班字 -> 6 组栈 -> p15 c9 c1 TCM
      -> 再判交班字 -> 0x02020FF8 拷 16 KiB (0x020CC000 -> 0x40000000) -> 0x020214FC

本脚本做三件事（全部实测，不靠静态推断）：
  1) 宿主 A9（严格模式，Cpu 默认）跑到交班写，读出真实交班字；
  2) 第二核独立实例（项目现有 k3ii/engine/secondcore.py，入口改成 0x02000200）：
     a. 先不给交班字，实测它是不是**真的在自旋**（控制组）；
     b. 再按硬件语义把 A9 的写投进共享 SRAM，看它走完协议；
  3) 变体：把第二核显式建模成 ARM1176（UC_CPU_ARM_1176，真正的非 A9 部件），
     验证这条路径不依赖 Unicorn 的默认模型。

只读镜像；不改 k3ii/；产物前缀 m24_core1boot_。
"""
import collections
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE, UcError)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_SPSR)

from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMAGE = os.path.join(HERE, "p0_image.bin")
RESET = 0x02000200
HANDOFF = 0xC0001FFC
SPIN_LD = 0x02000424          # 自旋循环头（ldr r1,[r0]）
SPIN_BNE = 0x02000430
JUMP = 0x02000434
CORE1 = 0x02020100
COPY_LOOP = 0x02021004
COPY_DONE = 0x02021014
POST_COPY = 0x020214FC
COPY_SRC = 0x020CC000
COPY_DST = 0x40000000
COPY_BYTES = 0x4000

MILESTONES = [
    (0x02000200, "复位入口（第二核从同一条复位向量起跑）"),
    (0x02000208, "复位第一条动作：0xC0001FFC <- 0xFFFFFFFF"),
    (0x0200020C, "mrc p15,0,r0,c0,c0,0  (读 MIDR)"),
    (0x02000218, "and r1,r0,#0xFFF0  (只留 part number)"),
    (0x02000228, "bne：判定「我不是 Cortex-A9」"),
    (0x02000420, "非 A9 分支入口（取交班字地址）"),
    (0x02000424, "自旋循环头：ldr r1,[0xC0001FFC]"),
    (0x0200042C, "cmp r1,#0xA55A5AA5"),
    (0x02000430, "bne 回 0x02000424（不等就继续转）"),
    (0x02000434, "相等 -> ldr r0,=0x02020100"),
    (0x02000438, "bx r0  (跳第二核主体)"),
    (0x02020100, "第二核主体入口"),
    (0x02020104, "bic r0,#0x80  (清 SCTLR.B)"),
    (0x02020108, "mcr p15,c1,c0,0  (写回 SCTLR)"),
    (0x0202010C, "第一次判交班字"),
    (0x0202011C, "beq 0x02020220（交班字相等 -> 跳过 SoC 初始化）"),
    (0x02020220, "6 组模式栈起点"),
    (0x0202025C, "p15 c9 c1,0 : 设 ITCM 基址"),
    (0x0202026C, "p15 c9 c1,0 : 写 ITCM 基址"),
    (0x02020274, "p15 c9 c1,1 : 设 DTCM 基址"),
    (0x02020288, "第二次判交班字"),
    (0x02020298, "beq 0x02020FF8"),
    (0x02020FF8, "16 KiB 拷贝：0x020CC000 -> 0x40000000"),
    (0x02021014, "16 KiB 拷贝结束"),
    (0x02021018, "bl 0x020B4CD0"),
    (0x02021024, "b 0x020214FC"),
    (0x020214FC, "拷贝后继续（本次任务的目标里程碑）"),
]
MS = dict(MILESTONES)


def u32(uc, addr):
    try:
        return int.from_bytes(bytes(uc.mem_read(addr, 4)), "little")
    except Exception:
        return None


# ============================================================ 阶段 1：宿主 A9
def host_phase(out):
    image = open(IMAGE, "rb").read()
    cpu = Cpu(image)                      # strict + devices，与 P-cold 同构
    cpu.timer_enable = False              # P-cold：定时器关
    writes = []
    midr = {}

    def on_w(u, access, address, size, value, user):
        if address <= HANDOFF < address + size:
            writes.append({"ins": cpu.ins, "pc": u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
                           "value": value & 0xFFFFFFFF, "size": size})

    a9_hits = {0x0200022C: 0, 0x02000420: 0, 0x02000434: 0, 0x02020100: 0,
               0x02020FF8: 0, 0x020214FC: 0}

    def on_c(u, address, size, user):
        if address in a9_hits:
            a9_hits[address] += 1
        if address == 0x02000210 and "midr" not in midr:
            midr["midr"] = u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF
        if address == 0x02000228 and "cmp" not in midr:
            midr["cmp"] = (u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                           u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF)

    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.mu.hook_add(UC_HOOK_CODE, on_c)
    r = cpu.run(entry=RESET, max_ins=700_000)
    out["host"] = {
        "instructions": cpu.ins,
        "stop": r["stop_reason"],
        "cpu_model": "UC_CPU_ARM_CORTEX_A9（k3ii/engine/cpu.py:98 ctl_set_cpu_model）",
        "midr_read_at_reset": midr.get("midr"),
        "midr_masked_vs_expected": midr.get("cmp"),
        "handoff_writes": writes,
        "handoff_value_now": u32(cpu.mu, HANDOFF),
        "sram_0xc0000000_present": u32(cpu.mu, HANDOFF) is not None,
        "a9_pc_hits": {"0x%08X" % a: n for a, n in a9_hits.items()},
        "pool_020004F0": ["0x%08X" % v for v in
                          (u32(cpu.mu, 0x020004F0), u32(cpu.mu, 0x020004F4),
                           u32(cpu.mu, 0x020004F8), u32(cpu.mu, 0x020004FC))],
    }
    h = out["host"]
    print("== 阶段 1：宿主 A9（P-cold 同构，strict + devices）==")
    print("  跑 %d 条，停因 %s" % (h["instructions"], h["stop"]))
    if h["midr_read_at_reset"] is not None:
        print("  A9 读到的 MIDR = 0x%08X（part=0x%03X）"
              % (h["midr_read_at_reset"], (h["midr_read_at_reset"] >> 4) & 0xFFF))
    if h["midr_masked_vs_expected"]:
        a, b = h["midr_masked_vs_expected"]
        print("  0x02000228 现场：r1(MIDR&0xFFF0)=0x%08X  r0(期望)=0x%08X -> %s"
              % (a, b, "A9 路径" if a == b else "非 A9 路径"))
    for w in writes:
        print("  交班写：ins=%d pc=0x%08X -> 0xC0001FFC = 0x%08X (size=%d)"
              % (w["ins"], w["pc"], w["value"], w["size"]))
    print("  宿主 SRAM[0xC0001FFC] 现在 = 0x%08X" % (h["handoff_value_now"] or 0))
    print("  A9 在本窗口内对这些 PC 的命中次数：%s" % h["a9_pc_hits"])
    print("  复位路径常量池 [0x020004F0..FC] = %s" % h["pool_020004F0"])
    print()
    return cpu, image


# ============================================================ 第二核驱动器
def make_state():
    return {
        "ins": 0, "ms": {}, "ms_order": [], "spin": 0, "deliver_at": None,
        "delivered": False, "deliver_enabled": False, "deliver": None,
        "first_value_seen": [], "last_pc": collections.deque(maxlen=48),
        "skips": 0, "svc": {}, "stop": None, "snap": {},
        "copy_verified": None, "unmapped": 0,
        "hot": {}, "pages": {}, "trans": [], "region": {},
        "prev_pc": None, "svc_sites": {}, "svc_sites_n": 0,
    }


def install_milestones(uc, st, image, deliver_value, deliver_iter=2, tag="core2"):
    """里程碑钩子 + 交班字投递（硬件语义：A9 的写对第二核可见）。"""
    def on_code(u, address, size, user):
        st["ins"] += 1
        st["last_pc"].append(address)
        # ---- 轨迹统计（post-copy 阶段要靠它说明「跑到了什么代码」）----
        st["hot"][address] = st["hot"].get(address, 0) + 1
        pg = address >> 12
        st["pages"][pg] = st["pages"].get(pg, 0) + 1
        pr = st["prev_pc"]
        if pr is not None and (pr >> 12) != pg and len(st["trans"]) < 400:
            st["trans"].append((st["ins"], pr, address))
        st["prev_pc"] = address
        # SVC 站点：UC_HOOK_INTR 里把 PC 投到分派器，所以「上一条在 X、这一条在分派器」
        # 精确等价于「X 处是一条 SVC」。不改 k3ii/，只在外面旁听。
        if address == SC2.SVC_DISPATCH and pr is not None:
            st["svc_sites_n"] += 1
            if pr not in st["svc_sites"] and len(st["svc_sites"]) < 40:
                try:
                    w = int.from_bytes(bytes(u.mem_read(pr, 4)), "little")
                except Exception:
                    w = 0
                st["svc_sites"][pr] = {"count": 0, "imm": w & 0xFFFFFF,
                                       "is_svc": (w & 0xFF000000) == 0xEF000000}
            if pr in st["svc_sites"]:
                st["svc_sites"][pr]["count"] += 1
        if address in MS:
            if address not in st["ms"]:
                st["ms"][address] = {"first_ins": st["ins"], "hits": 0, "name": MS[address]}
                st["ms_order"].append(address)
            st["ms"][address]["hits"] += 1
        # ---- 关键现场取样（都在「上一条指令执行完」的时刻）----
        if address == 0x02000210:
            st["snap"]["midr"] = u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF
        elif address == 0x02000228:
            st["snap"]["bne_operands"] = (u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                                          u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF)
        elif address == SPIN_LD:
            st["spin"] += 1
            cur = u32(u, HANDOFF)
            if len(st["first_value_seen"]) < 4:
                st["first_value_seen"].append((st["ins"], cur))
            if st["deliver_enabled"] and not st["delivered"] and st["spin"] >= deliver_iter:
                u.mem_write(HANDOFF, deliver_value.to_bytes(4, "little"))
                st["delivered"] = True
                st["deliver"] = {"ins": st["ins"], "spin_iter": st["spin"],
                                 "value": deliver_value, "addr": HANDOFF,
                                 "source": "宿主 A9 实测写（0x022EC3BC）镜像进共享 SRAM"}
        elif address == 0x02000430:
            sv = st["snap"].setdefault("spin_values", [])
            v = (u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                 u.reg_read(UC_ARM_REG_R2) & 0xFFFFFFFF)
            if len(sv) < 6:
                sv.append(v)
            else:
                sv[-1] = v          # 只保留前 5 个 + 最新 1 个
        elif address == CORE1:
            st["snap"]["core1_entry"] = {
                "cpsr": u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                "sp": u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                "lr": u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF,
                "handoff": u32(u, HANDOFF),
                "sctlr_pre": None,
            }
        elif address == 0x02020110:
            st["snap"]["handoff_at_0201_10"] = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
        elif address == 0x0202025C:
            st["snap"]["tcm_itcm_base_arg"] = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
        elif address == 0x02020274:
            st["snap"]["tcm_dtcm_base_arg"] = u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF
        elif address == 0x02020294:
            st["snap"]["handoff_at_0202_cmp"] = (u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                                                u.reg_read(UC_ARM_REG_R2) & 0xFFFFFFFF)
        elif address == COPY_LOOP:
            st["snap"]["copy_loop_hits"] = st["snap"].get("copy_loop_hits", 0) + 1
            st["snap"]["copy_regs"] = (u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF,
                                       u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF,
                                       u.reg_read(UC_ARM_REG_R2) & 0xFFFFFFFF)
        elif address == COPY_DONE:
            got = bytes(u.mem_read(COPY_DST, 16))
            want = image[COPY_SRC - 0x02000000: COPY_SRC - 0x02000000 + 16]
            full_got = bytes(u.mem_read(COPY_DST, COPY_BYTES))
            full_want = image[COPY_SRC - 0x02000000: COPY_SRC - 0x02000000 + COPY_BYTES]
            st["copy_verified"] = {
                "first16_dst": got.hex(), "first16_src_image": want.hex(),
                "first16_equal": got == want,
                "full_4k_equal": full_got == full_want,
                "bytes_compared": COPY_BYTES,
            }
    uc.hook_add(UC_HOOK_CODE, on_code)


# ============================================================ 阶段 2：第二核（项目现有模型）
def core2_phase(cpu, out, chunk=100_000, control_chunk=300_000, cap=1_500_000,
                post_copy_budget=200_000):
    t0 = time.time()
    sc = SC2.SecondCore(cpu, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    st = make_state()
    image = cpu.image
    deliver_value = u32(cpu.mu, HANDOFF)
    print("== 阶段 2：第二核独立实例（k3ii/engine/secondcore.py，入口 0x02000200）==")
    print("  实例 CPU 模型：Unicorn 默认（未调 ctl_set_cpu_model）")
    print("  环境：%d 个内存区，code ranges=%s" % (len(list(sc.uc.mem_regions())), SC2.CODE_RANGES))
    print("  交班字地址 0x%08X 在实例里当前 = 0x%08X（从宿主内存拷来）"
          % (HANDOFF, u32(sc.uc, HANDOFF) or 0))
    install_milestones(sc.uc, st, image, deliver_value)

    # 额外记录第二核对交班字自己的写（复位第一条动作）
    own_writes = []

    def on_w(u, access, address, size, value, user):
        if address <= HANDOFF < address + size:
            own_writes.append({"ins": st["ins"], "value": value & 0xFFFFFFFF,
                               "pc": u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF})
    sc.uc.hook_add(UC_HOOK_MEM_WRITE, on_w)

    sc.reset()
    sc.uc.reg_write(UC_ARM_REG_PC, RESET)
    sc.pc = RESET
    # --- 2a 控制组：不给交班字，实测是否真的自旋 ---
    t_a = time.time()
    sc.run(max_ins=control_chunk, timeout_s=60.0)
    a_spin = st["spin"]
    a_pc = sc.uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    print("  [2a 控制组] 不给交班字，跑 %d 条：ins=%d 自旋迭代=%d pc=0x%08X reason=%s"
          % (control_chunk, st["ins"], a_spin, a_pc, "spin" if a_pc in
             (SPIN_LD, 0x0200042C, SPIN_BNE) else "elsewhere"))
    print("             期间读到的交班字：%s" % st["first_value_seen"])
    control = {"ins": st["ins"], "spin_iters": a_spin, "pc": a_pc,
               "stuck_in_spin": a_pc in (SPIN_LD, 0x0200042C, SPIN_BNE),
               "values_seen": list(st["first_value_seen"]),
               "milestones": {("0x%08X" % a): st["ms"][a]["first_ins"] for a in st["ms_order"]}}

    # --- 2b 按硬件语义投递 A9 的写，继续跑 ---
    st["deliver_enabled"] = True
    st["spin"] = 0            # 从当前开始重新数，deliver_iter=2 -> 先完整转一圈再投递
    post_copy_ins = None
    steps = 0
    t_b = time.time()
    while st["ins"] < cap:
        ui = getattr(sc, "unknown_intr", None)
        if ui is not None:
            st["stop"] = ("unknown-intr", ui)
            break
        r = sc.run(max_ins=chunk, timeout_s=60.0)
        steps += 1
        if r["reason"] == "uc-error":
            st["stop"] = ("uc-error", r["error"])
            break
        if r["guard"]:
            st["stop"] = ("pc-guard", r["guard"])
            break
        pc_now = sc.uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        if POST_COPY in st["ms"] and post_copy_ins is None:
            post_copy_ins = st["ms"][POST_COPY]["first_ins"]
        if post_copy_ins is not None and st["ins"] >= post_copy_ins + post_copy_budget:
            st["stop"] = ("post-copy-budget", pc_now)
            break
    elapsed_b = time.time() - t_b
    result = {
        "control": control,
        "own_writes_to_handoff": own_writes,
        "delivered": st["deliver"],
        "milestones": [{"addr": "0x%08X" % a, "name": MS[a],
                        "first_ins": st["ms"][a]["first_ins"],
                        "hits": st["ms"][a]["hits"]}
                       for a in st["ms_order"]],
        "snap": {k: (list(v) if isinstance(v, tuple) else v)
                 for k, v in st["snap"].items()},
        "spin_iters_total": st["spin"],
        "copy_verified": st["copy_verified"],
        "ins": st["ins"], "stop": st["stop"],
        "final_pc": sc.uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
        "final_cpsr": sc.uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
        "svc": dict(sc.svc), "skips": sc.skips,
        "unmapped_page_fills": len(sc.unmapped_pages),
        "unmapped_pages": ["0x%08X" % x for x in sc.unmapped_pages[:20]],
        "svc_sites_total": st["svc_sites_n"],
        "svc_sites": [{"pc": "0x%08X" % a, "imm": d["imm"], "count": d["count"],
                       "is_svc_encoding": d["is_svc"]}
                      for a, d in sorted(st["svc_sites"].items(), key=lambda kv: -kv[1]["count"])],
        "last_pcs": list(st["last_pc"])[-16:],
        "elapsed_s": round(time.time() - t0, 2),
    }
    print("  [2b 主跑] 投递点：ins=%d 自旋第 %d 圈 -> 0x%08X = 0x%08X"
          % (st["deliver"]["ins"], st["deliver"]["spin_iter"], HANDOFF, st["deliver"]["value"]))
    print("  共执行 %d 条，停止：%s，末 pc=0x%08X" % (st["ins"], st["stop"], result["final_pc"]))
    print("  里程碑：")
    for a in st["ms_order"]:
        m = st["ms"][a]
        print("    0x%08X  ins=%-8d hits=%-5d %s" % (a, m["first_ins"], m["hits"], MS[a]))
    if st["copy_verified"]:
        cv = st["copy_verified"]
        print("  16 KiB 拷贝校验：首 16 字节相等=%s，整 16 KiB 相等=%s"
              % (cv["first16_equal"], cv["full_4k_equal"]))

    print("  SVC：共投递 %d 次；落到分派器 0x%08X；站点 %s"
          % (sum(d["count"] for d in st["svc_sites"].values()), SC2.SVC_DISPATCH,
             ", ".join("0x%08X(imm#%d)×%d" % (a, d["imm"], d["count"])
                       for a, d in sorted(st["svc_sites"].items(),
                                          key=lambda kv: -kv[1]["count"])[:6])))
    # ---------- post-copy 轨迹 ----------
    hot = sorted(st["hot"].items(), key=lambda kv: -kv[1])[:12]
    pages = sorted(st["pages"].items(), key=lambda kv: -kv[1])[:12]
    print("  [post-copy 轨迹] top12 最热 PC：")
    for pc, n in hot:
        print("     0x%08X  %d 次" % (pc, n))
    print("   top10 页（4 KiB）：")
    for pg, n in pages:
        print("     0x%08X..0x%08X  %d 条" % (pg << 12, (pg << 12) + 0xFFF, n))
    trans = [(i, a, b) for (i, a, b) in st["trans"] if i > (st["ms"].get(POST_COPY, {}).get("first_ins") or 0)]
    print("   跨页转移（post-copy 之后，前 24 条，共记录 %d）：" % len(trans))
    for i, a, b in trans[:24]:
        print("     ins=%-8d 0x%08X -> 0x%08X" % (i, a, b))
    res_extra = {"hot": [["0x%08X" % pc, n] for pc, n in hot],
                 "pages": [["0x%08X" % (pg << 12), n] for pg, n in pages],
                 "transitions_after_post_copy": [["0x%08X" % a, "0x%08X" % b, i] for i, a, b in trans[:120]]}
    result.update(res_extra)
    print()
    out["core2"] = result
    return sc, st


# ============================================================ 阶段 3：ARM1176 变体
def copy_mem(src_uc, dst_uc, log):
    """与 k3ii/engine/secondcore._map_from_host 同一套裁剪规则（只复用常量）。"""
    regions = []
    for b, e, _p in src_uc.mem_regions():
        lo, hi = b, e + 1
        if lo < SC2.ROM[1] and SC2.ROM[0] < hi:
            lo, hi = max(lo, SC2.ROM[0]), min(hi, SC2.ROM[1])
        elif SC2.DRAM[0] <= lo < SC2.DRAM[1]:
            hi = min(hi, SC2.DRAM[1])
        if hi - lo > 0x2000000:
            continue
        if hi <= 0x10000:
            continue
        try:
            dst_uc.mem_map(lo, hi - lo)
        except Exception:
            continue
        try:
            dst_uc.mem_write(lo, bytes(src_uc.mem_read(lo, hi - lo)))
            regions.append((lo, hi - lo))
        except Exception:
            pass
    for base, size in ((0x00000000, 0x00010000), (0x00100000, 0x00100000),
                       (0x01000000, 0x00100000), (0x0D000000, 0x00010000),
                       (0x30080000, 0x00001000), (0xD0000000, 0x00010000)):
        try:
            dst_uc.mem_map(base, size)
        except Exception:
            pass
    log["regions"] = len(regions)
    return regions


def variant_1176(cpu, out, budget=600_000, post_copy_budget=200_000):
    image = cpu.image
    print("== 阶段 3：变体 —— 把第二核显式建模成 ARM1176（UC_CPU_ARM_1176，真部件模型）==")
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.ctl_set_cpu_model(unicorn.arm_const.UC_CPU_ARM_1176)
    rep = {}
    copy_mem(cpu.mu, uc, rep)
    st = make_state()
    deliver_value = u32(cpu.mu, HANDOFF)

    def on_inv(u, user):
        st["skips"] += 1
        u.reg_write(UC_ARM_REG_PC, (u.reg_read(UC_ARM_REG_PC) + 4) & 0xFFFFFFFF)
        return True

    def on_intr(u, intno, user):
        st["svc"][intno] = st["svc"].get(intno, 0) + 1
        if intno == 2:
            pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
            u.reg_write(UC_ARM_REG_CPSR, (u.reg_read(UC_ARM_REG_CPSR) & ~0x1F) | 0x13 | 0xC0)
            u.reg_write(UC_ARM_REG_SPSR, u.reg_read(UC_ARM_REG_CPSR))
            u.reg_write(UC_ARM_REG_LR, pc)
            u.reg_write(UC_ARM_REG_PC, SC2.SVC_DISPATCH)
            return True
        st["stop"] = ("intr", intno)
        u.emu_stop()
        return True

    def on_unm(u, access, address, size, value, user):
        st["unmapped"] += 1
        try:
            u.mem_map(address & ~0xFFF, 0x1000)
            return True
        except Exception:
            return False

    install_milestones(uc, st, image, deliver_value, deliver_iter=2, tag="1176")
    uc.hook_add(UC_HOOK_INSN_INVALID, on_inv)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unm)

    def one(pc, n):
        try:
            uc.emu_start(pc, 0, 0, n)
        except UcError as exc:
            return str(exc)[:48]
        return None

    uc.reg_write(UC_ARM_REG_CPSR, 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_PC, RESET)
    err = one(RESET, 200_000)          # 控制组：不给交班字
    print("  [3a 控制组] ins=%d 自旋迭代=%d pc=0x%08X err=%s"
          % (st["ins"], st["spin"], uc.reg_read(UC_ARM_REG_PC), err))
    st["deliver_enabled"] = True
    st["spin"] = 0
    post_copy_ins = None
    while st["ins"] < budget and not err:
        err = one(uc.reg_read(UC_ARM_REG_PC), 50_000)
        if POST_COPY in st["ms"] and post_copy_ins is None:
            post_copy_ins = st["ms"][POST_COPY]["first_ins"]
        if post_copy_ins is not None and st["ins"] >= post_copy_ins + post_copy_budget:
            break
    res = {
        "cpu_model": "UC_CPU_ARM_1176",
        "midr": st["snap"].get("midr"),
        "milestones": [{"addr": "0x%08X" % a, "name": MS[a],
                        "first_ins": st["ms"][a]["first_ins"], "hits": st["ms"][a]["hits"]}
                       for a in st["ms_order"]],
        "ins": st["ins"], "final_pc": uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
        "delivered": st["deliver"], "skips": st["skips"], "intr": dict(st["svc"]),
        "copy_verified": st["copy_verified"], "stop": st["stop"], "err": err,
        "snap": {k: (list(v) if isinstance(v, tuple) else v) for k, v in st["snap"].items()},
        "regions": rep,
    }
    midr = res["midr"]
    print("  第二核 MIDR = %s -> part=0x%03X -> %s"
          % ("0x%08X" % midr if midr is not None else "None",
             ((midr >> 4) & 0xFFF) if midr is not None else 0,
             "非 A9" if midr is not None and (midr & 0xFFF0) != 0xC090 else "A9"))
    print("  里程碑：")
    for a in st["ms_order"]:
        m = st["ms"][a]
        print("    0x%08X  ins=%-8d hits=%-5d %s" % (a, m["first_ins"], m["hits"], MS[a]))
    print("  共 %d 条，末 pc=0x%08X，跳过指令 %d，异常 %s"
          % (res["ins"], res["final_pc"], res["skips"], res["intr"]))
    if st["copy_verified"]:
        print("  16 KiB 拷贝校验：整 16 KiB 相等=%s" % st["copy_verified"]["full_4k_equal"])
    print()
    out["variant_1176"] = res
    return res


def main():
    t0 = time.time()
    out = {"when": time.strftime("%Y-%m-%d %H:%M:%S"), "unicorn": getattr(unicorn, "__version__", "?")}
    cpu, image = host_phase(out)
    core2_phase(cpu, out)
    variant_1176(cpu, out)
    out["elapsed_s"] = round(time.time() - t0, 1)
    js = os.path.join(HERE, "m24_core1boot_run.json")
    with open(js, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("总耗时 %.1f s，JSON -> %s" % (out["elapsed_s"], os.path.basename(js)))
    return out


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        raise SystemExit(1)
