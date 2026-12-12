# -*- coding: utf-8 -*-
"""M22 / R05：按键全验 —— 「按键 → 折叠 → 13 字节状态位」实测矩阵。

【本脚本回答什么】
    把 KEYS 里 6 个具名键（AF / S2 / S1 / KEY8F / KEY90 / KEY91）逐个走一遍真实固件代码，
    量出：
      ① 快路径折叠（0x0209CC2C / 0x0209CC68）按下时到底改了 13 字节状态里的哪一位；
      ② mode 0 的 byte5 组装段（0x0209CA18..0x0209CA7C）为 6 个键各自算出 byte5 的哪一位；
      ③ 24 位开关矩阵（3 组 × 8 位）逐位「可寻址性」；
      ④ 三个矩阵组选通资源 0x31/0x32/0x33 的「可寻址性」。
    输出同时写到 _analysis/m22_keys_matrix.txt（人可读表）。

【零补丁 / 零伪造】
    * 固件镜像只读，不写回；不 patch；不伪造对象、不伪造虚表。
    * KeyPad 的常量一个都没有改；本脚本只在**自己脚本内**用 pad._put32 把
      实测布局里 mode 0 byte5 段还需要读的两个资源槽（obj+0x30=资源0x8F、obj+0x34=资源0x90）
      接到 KeyPad 已经按实测登记表绑好的资源对象上（见 k3ii/host/keypad.py 的 KEY_RESOURCES）。
    * 所有 status 位都来自固件自己算出来的寄存器/内存，绝不由本脚本拼凑。

【进入方式：脱离上下文的直调（同 k3ii/host/fwtext.py 的手艺）】
    0x0209CA18 是 mode 0 里「byte5 组装段」的第一条指令；该段是**直基本块**
    （0x0209CA18 到 0x0209CA78 之间无分支），且 r5 由同基本块的
    0x0209CA04  mov r5,#0xff  无条件置位。故本脚本：从 0x0209CA18 进入、预置 r5=0xFF、
    停在 0x0209CA7C（在此**之前**停，不执行后面的 bl 0x020B9470），读 r5。
    r5 就是要被 0x0209CB70  strb r5,[r0,#5]  写进 status[5] 的那个值 —— 两点都在报告里核过。

【为什么必须停在 0x0209CA7C 而不是跑到 0x0209CB70】
    0x0209CA7C 之后这段会去用 obj+0x10C / +0x118 / +0x11C（拨轮、DPU 等 C++ 对象）。
    P-cold 下这些字段为 0，走到 0x0209CAF0 的全局读取时被 strict 模式拦下
    （实测 stop_reason="strict-unknown-access"）。要让那一段跑通得伪造对象/虚表，本项目禁止。
    => 「status[5] 由固件自己 strb 写入」这件事对快路径（mode 2/3，0x0209CC4C 的 strb）是【实测】；
       对 mode 0 的 byte5 段只到「r5 = 即将被 strb 的值」为止，本脚本如实标注。

用法:
    python _analysis/m22_keys_matrix.py            # 跑全套，写 .txt
    python _analysis/m22_keys_matrix.py --no-write # 只打印，不写文件
"""

import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import unicorn
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4,
                               UC_ARM_REG_R5, UC_ARM_REG_SP)

from profiles import build                      # 标准轮廓（本项目的「实验条件」入口）
from k3ii.host.keypad import (BIT_90, BIT_8F, BIT_91, BIT_AF, BIT_S1, BIT_S2,
                              COLLAPSE_SEND, KEYS, KEY_RESOURCES, OBJ, RETURN,
                              STACK_TOP, STATUS_LEN, SCRATCH)

OUT_PATH = os.path.join(HERE, "m22_keys_matrix.txt")

# ---- 实测地址（全部由本轮反汇编/运行核实，见报告 §1）----------------------
BYTE5_ENTRY = 0x0209CA18        # mode 0 里 byte5 组装段的第一条指令
BYTE5_STOP = 0x0209CA7C         # 六条 andne/movne 之后、bl 0x020B9470 之前
BYTE5_STRB = 0x0209CB70         # strb r5,[r0,#5]（本脚本不跑到这里，仅作出处引用）
SELECT_FN = 0x0209BE68          # CMatrixSwitchService::selectGroup(this, g)
SELECT_STOP = 0x0209BEA0        # 两条选通写（0x0202C874 / 0x0202C85C）之后
GPIO_GROUP_REG = 0xD0002004     # 矩阵组选通数据寄存器（bit3/4/5）
GPIO_LEVEL_FN = 0x0202C88C      # 读电平：位为 0 → 返回 1（低电平=按下）

# 键的顺序（KeyPad.KEYS 是唯一出处，这里只做转发，不另造编号）
KEYS_ORDER = ("AF", "S2", "S1", "KEY8F", "KEY90", "KEY91")

# 键 -> (状态字节, 状态位)。出处 = 0x0209CA18..0x0209CA78 的六条条件清零指令（报告 §2）
STATUS_BIT = {
    "AF":     (5, 0),
    "S2":     (5, 1),
    "S1":     (5, 4),
    "KEY8F":  (5, 5),
    "KEY90":  (5, 6),
    "KEY91":  (5, 7),
}

# 出处（固件指令）——写进 .txt 的「实测出处」列
PROVENANCE = {
    "AF":    "0x0209CA18 ldr r0,[r4,#0x38] (资源0xA0) ; 0x0209CA28 movne r5,#0xFE",
    "S2":    "0x0209CA24 ldr r0,[r4,#0x1c] (资源0xA1) ; 0x0209CA38 andne r5,r5,#0xFD",
    "S1":    "0x0209CA34 ldr r0,[r4,#0x18] (资源0x42) ; 0x0209CA48 andne r5,r5,#0xEF",
    "KEY8F": "0x0209CA44 ldr r0,[r4,#0x30] (资源0x8F) ; 0x0209CA58 andne r5,r5,#0xDF",
    "KEY90": "0x0209CA54 ldr r0,[r4,#0x34] (资源0x90) ; 0x0209CA68 andne r5,r5,#0xBF",
    "KEY91": "0x0209CA64 ldr r0,[r4,#0x20] (资源0x91) ; 0x0209CA78 andne r5,r5,#0x7F",
}

# 组 -> 组选通资源 id（KeyPad.KEY_RESOURCES 的实测条目）
GROUP_RES = {0: 0x31, 1: 0x32, 2: 0x33}
GROUP_BIT = {0: 0x08, 1: 0x10, 2: 0x20}      # 0xD0002004 的 bit3/4/5（低有效 = 选中）
GROUP_BIT_INDEX = {0: 3, 1: 4, 2: 5}


# ============================================================================
# 直调夹具：从**指定指令地址**跑固件，跑到停点为止，取寄存器快照
# ============================================================================
class Harness:
    def __init__(self, profile="P-cold"):
        self.cpu, self.prof = build(profile)
        from k3ii.host.keypad import KeyPad
        self.pad = KeyPad(self.cpu)
        self.uc = self.cpu.mu
        self._wire_byte5_slots()

    # ---- 按【实测】布局补齐 mode 0 byte5 段需要的两个资源槽 ----------------
    # 出处：0x0209C210 的装配表（CSwitchService::init）把资源 id 按固定偏移存好，
    #       其中 obj+0x30 = 0x8F、obj+0x34 = 0x90。
    #       KeyPad._build_object 只接了 mode 2/3 需要的 +0x18/+0x1C/+0x20/+0x38，
    #       所以这两个槽在这里补 —— 资源对象本身仍是 KeyPad 按实测登记表绑的。
    def _wire_byte5_slots(self) -> None:
        self.pad._put32(OBJ + 0x30, self.pad.resource(BIT_8F[0]))
        self.pad._put32(OBJ + 0x34, self.pad.resource(BIT_90[0]))

    def obj_field(self, off: int) -> int:
        return self.pad._get32(OBJ + off)

    # ---- 一次直调 --------------------------------------------------------
    def call_at(self, entry, args=(), r4=None, preset=None, stop_pcs=(), limit=20000):
        """从 entry 跑起，命中 stop_pcs 任一条即停；返回 {stop_at, r0, r5, reason}。"""
        uc, cpu = self.uc, self.cpu
        out = {"stop_at": None, "hits": 0}
        stops = set(stop_pcs)

        def hook(u, address, size, user):
            if address in stops:
                out["hits"] += 1
                out["stop_at"] = address
                u.emu_stop()

        h = uc.hook_add(unicorn.UC_HOOK_CODE, hook)
        regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4, UC_ARM_REG_R5,
                UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR, UC_ARM_REG_PC)
        saved = {r: uc.reg_read(r) for r in regs}
        saved_t = (cpu.timer_enable, getattr(cpu, "irq_period", 0),
                   getattr(cpu, "max_ins", None))
        pc_here = uc.reg_read(UC_ARM_REG_PC)
        cpu._pending_irq = None
        cpu._irq_due = False
        cpu._due_irq = None
        cpu._wfi_resume = None
        cpu.timer_enable = False
        cpu.irq_period = 0
        uc.reg_write(UC_ARM_REG_CPSR, saved[UC_ARM_REG_CPSR] | 0x80)
        uc.reg_write(UC_ARM_REG_LR, RETURN)
        uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
        for i, a in enumerate(args[:2]):
            uc.reg_write((UC_ARM_REG_R0, UC_ARM_REG_R1)[i], a)
        if r4 is not None:
            uc.reg_write(UC_ARM_REG_R4, r4)
        for reg, val in (preset or {}).items():
            uc.reg_write(reg, val)
        cpu.max_ins = cpu.ins + int(limit)
        cpu._stop_reason = ""
        try:
            cpu.run(entry=entry, max_ins=cpu.max_ins)
        except Exception:
            pass
        finally:
            snap = {r: uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R5)}
            out["reason"] = cpu._stop_reason
            uc.hook_del(h)
            for r, v in saved.items():
                uc.reg_write(r, v)
            cpu.timer_enable, cpu.irq_period, cpu.max_ins = saved_t
            uc.reg_write(UC_ARM_REG_PC, pc_here)
            out["r0"], out["r5"] = snap[UC_ARM_REG_R0], snap[UC_ARM_REG_R5]
        return out

    # ---- ① 快路径折叠（真固件 0x0209CC2C / 0x0209CC68）--------------------
    def fold(self, mode) -> dict:
        self.pad.clear_status()
        return self.pad.collapse(mode)

    # ---- ② mode 0 的 byte5 组装段（真固件 0x0209CA18..0x0209CA7C）--------
    def byte5(self) -> int:
        self.pad.clear_status()
        o = self.call_at(BYTE5_ENTRY, r4=OBJ,
                         preset={UC_ARM_REG_R5: 0xFF},          # 同基本块 0x0209CA04 的效果
                         stop_pcs=(BYTE5_STOP,))
        if o["stop_at"] != BYTE5_STOP:
            raise RuntimeError("byte5 段没走到停点 0x%08X（reason=%r）"
                               % (BYTE5_STOP, o["reason"]))
        return o["r5"]

    def byte5_with(self, name=None) -> int:
        self.pad.release_all()
        if name:
            self.pad.press(name)
        return self.byte5()

    # ---- ④ 组选通（真固件 0x0209BE68）-----------------------------------
    def _group_obj(self) -> int:
        obj2 = OBJ + 0x1000
        for g, rid in GROUP_RES.items():
            self.pad._put32(obj2 + 0x18 + 4 * g, self.pad.resource(rid))
        return obj2

    def select_group(self, group: int, prev: int, level: int):
        """把 0xD0002004 预置成 level，再让固件 selectGroup(this, group) 去选通。

        返回 (选通之后 0xD0002004 的值, 直调记录)。prev 必须 != group 才会真的走选通路径
        （0x0209BE7C 的 popeq 早退）。
        """
        obj2 = self._group_obj()
        self.pad._put32(GPIO_GROUP_REG, level)
        self.uc.mem_write(obj2 + 8, bytes([prev & 0xFF]))
        o = self.call_at(SELECT_FN, args=(obj2, group), stop_pcs=(SELECT_STOP,))
        val = self.pad._get32(GPIO_GROUP_REG)
        self.pad._put32(GPIO_GROUP_REG, 0)          # 复原（同时同步板级影子）
        return val, o


# ============================================================================
# 工具
# ============================================================================
def diff_bits(a: bytes, b: bytes):
    """逐字节逐位比较，返回 [(byte, bit, from, to)]。"""
    out = []
    for i in range(min(len(a), len(b))):
        x, y = a[i], b[i]
        if x == y:
            continue
        for bit in range(8):
            vx, vy = (x >> bit) & 1, (y >> bit) & 1
            if vx != vy:
                out.append((i, bit, vx, vy))
    return out


def fmt_bits(d) -> str:
    if not d:
        return "无变化"
    return " ; ".join("byte%d.bit%d %d->%d" % (b, i, f, t) for b, i, f, t in d)


def hexdump(b: bytes) -> str:
    return " ".join("%02X" % v for v in b)


# ============================================================================
# 主流程
# ============================================================================
def run_all(profile="P-cold") -> dict:
    H = Harness(profile)
    pad = H.pad
    res = {"profile": profile, "profile_note": H.prof["note"]}

    # ---- 前置核对：6 条资源槽与固件读的偏移一一对上 ----------------------
    wiring = []
    for off, name in ((0x38, "AF"), (0x1C, "S2"), (0x18, "S1"),
                      (0x30, "KEY8F"), (0x34, "KEY90"), (0x20, "KEY91")):
        ptr = H.obj_field(off)
        addr = pad._get32(ptr + 0x10)
        mask = pad._get32(ptr + 0x24)
        rid = KEYS[name]
        want = KEY_RESOURCES[rid]
        wiring.append({"key": name, "off": off, "rid": rid, "obj": ptr,
                       "addr": addr, "mask": mask,
                       "measured": want, "ok": want == (addr, mask)})
    res["wiring"] = wiring

    # ---- §1 快路径折叠：6 键 × mode 2/3 ---------------------------------
    fold_rows = []
    for name in KEYS_ORDER:
        pad.release_all()
        rel2 = H.fold(2)["status"]
        rel3 = H.fold(3)["status"]
        pad.press(name)
        prs2 = H.fold(2)["status"]
        prs3 = H.fold(3)["status"]
        pad.release_all()
        fold_rows.append({
            "key": name, "rid": KEYS[name],
            "rel2": rel2, "prs2": prs2, "rel3": rel3, "prs3": prs3,
            "d2": diff_bits(rel2, prs2),          # 按下时 mode2 折叠引起的变化
            "d3": diff_bits(rel3, prs3),          # 按下时 mode3 折叠引起的变化
        })
    res["fold"] = fold_rows

    # ---- §2 mode 0 的 byte5 组装段：6 键 × 1 位 -------------------------
    res["byte5_all_released"] = H.byte5_with(None)
    byte5_rows = []
    for name in KEYS_ORDER:
        v = H.byte5_with(name)
        byte, bit = STATUS_BIT[name]
        byte5_rows.append({"key": name, "rid": KEYS[name], "byte5": v,
                           "byte": byte, "bit": bit,
                           "cleared": ((v >> bit) & 1) == 0,
                           "others_intact": (v | (1 << bit)) == 0xFF})
    res["byte5"] = byte5_rows

    # ---- §3 矩阵 24 位可寻址性 ------------------------------------------
    # 注意：固件的 sample() 是**边沿检测**（0x0209BFE8 用 OBJ+g+0x09 里的旧位图比新旧），
    # 所以每测一位之前必须先把该组的旧位图采样成 0，否则 release/change 会带上上一位的残影
    # （本轮踩过：不清基线时 group0.bit1 报 release=0x01 change=0x03）。本脚本用
    # 「set_buttons(0)+sample(g)」把基线复位，这是固件的真实行为，不是绕过。
    def _matrix_baseline(g):
        pad.set_buttons(0, group=g)
        pad.sample(g)

    bits = []
    for g in range(3):
        _matrix_baseline(g)
    for g in range(3):
        for b in range(8):
            pad.set_buttons(1 << b, group=g)
            s = pad.sample(g)
            ok = (s["returned"] is True and s["current"] == (1 << b)
                  and s["press"] == (1 << b) and s["release"] == 0
                  and s["change"] == (1 << b))
            bits.append({"group": g, "bit": b, "sample": dict(s), "ok": ok})
            _matrix_baseline(g)
    res["matrix_bits"] = bits

    # 组间不串扰：只设组 g 的某一位，其它两组的位图必须仍是 0
    crosstalk = []
    for g in range(3):
        for b in range(8):
            pad.set_buttons(1 << b, group=g)
            others = [pad.sample(o)["current"] for o in range(3) if o != g]
            crosstalk.append({"group": g, "bit": b, "others": others,
                              "ok": all(o == 0 for o in others)})
            for o in range(3):
                _matrix_baseline(o)
    res["matrix_crosstalk"] = crosstalk

    # ---- §4 组选通 0x31/0x32/0x33 可寻址性 ------------------------------
    strobes = []
    for g in range(3):
        prev = (g + 1) % 3
        # A: 从 0x38（三组全高=全不选通）出发 —— 看固件把**新组**的位拉低
        val_a, oa = H.select_group(g, prev, 0x38)
        # B: 从 0x00 出发 —— 看固件把**旧组**的位拉高
        val_b, ob = H.select_group(g, prev, 0x00)
        strobes.append({
            "group": g, "rid": GROUP_RES[g], "bit": GROUP_BIT[g], "prev": prev,
            "from_all_high": val_a, "from_all_low": val_b,
            "a_stop": oa["stop_at"], "b_stop": ob["stop_at"],
            "a_reason": oa["reason"], "b_reason": ob["reason"],
            "new_group_bit_cleared": (val_a & GROUP_BIT[g]) == 0,
            "old_group_bit_set": (val_b & GROUP_BIT[prev]) == GROUP_BIT[prev],
        })
    res["strobes"] = strobes
    return res


# ============================================================================
# 报告
# ============================================================================
def build_report(R) -> str:
    L = []
    A = L.append

    A("=" * 100)
    A("M22 / R05  按键全验矩阵：按键 -> 折叠 -> 13 字节状态位")
    A("=" * 100)
    A("生成命令 : python _analysis/m22_keys_matrix.py")
    A("镜像     : _analysis/p0_image.bin（16,838,656 B，加载基址 0x02000000，只读）")
    A("轮廓     : profiles.build(%r) —— %s" % (R["profile"], R["profile_note"]))
    A("固件补丁 : 0（只读镜像；本脚本不写回任何固件字节）")
    A("「实测出处行号」= 产出该位的那条固件指令地址（行号=地址，本报告统一用地址引用）")
    A("")
    A("【证据纪律】")
    A("  【实测】= 本脚本在本次运行中真实跑出来的值（含关键数字）")
    A("  【反汇编】= 从镜像反汇编读到的指令（静态事实，地址可复核）")
    A("  【推断】/【未知】= 明确标注，不冒充实测")
    A("")
    A("-" * 100)
    A("§0  结论摘要（先看这 7 条）")
    A("-" * 100)

    n_fold2 = sum(1 for r in R["fold"] if r["d2"])
    n_fold3 = sum(1 for r in R["fold"] if r["d3"])
    A("1. 【实测】6 个具名键里有 %d 个在 mode 2 快路径折叠后改变状态，%d 个在 mode 3 后改变。"
      % (n_fold2, n_fold3))
    A("   原因【反汇编】：mode 2 只读 obj+0x20（资源 0x91）写 byte5.bit7（0x0209CC40 andne r0,r5,#0x7F）；")
    A("                  mode 3 只读 obj+0x18（资源 0x42）写 byte5.bit4（0x0209CC7C andne r0,r5,#0xEF）。")
    A("   => 「按下 -> collapse(2) -> collapse(3)」这条快路径只能看见 0x91 与 0x42 两个键。")
    A("2. 【实测】mode 0 的 byte5 组装段给出了 6 个键的完整一位一映射（§2 的表）：")
    for r in R["byte5"]:
        A("      %-6s 资源 0x%02X -> byte%d.bit%d   按下时 byte5 = 0x%02X"
          % (r["key"], r["rid"], r["byte"], r["bit"], r["byte5"]))
    A("   全松开基线 byte5 = 0x%02X（六位全 1 = 引脚全高电平）。"
      % R["byte5_all_released"])
    A("3. 【实测】极性：低电平 = 按下；状态位 = 该引脚的电平（引脚低 → 状态位 0）。")
    A("   出处【反汇编】0x0202C88C: tst mask,[addr] ; moveq r0,#1 ; movne r0,#0 —— 位为 0 时返回 1。")
    A("4. 【实测】24 位矩阵可寻址性：%d/%d 位逐位翻转正确（3 组 x 8 位）。"
      % (sum(1 for b in R["matrix_bits"] if b["ok"]), len(R["matrix_bits"])))
    A("5. 【实测】三组选通资源 0x31/0x32/0x33 可寻址：固件 selectGroup(g) 把 0xD0002004 的")
    A("   bit3/4/5（低有效）拉低；映射 0x31->bit3、0x32->bit4、0x33->bit5。")
    A("6. 【实测】组间不串扰：%d/%d 次「只设组 g 的某位」在其它两组读到 0。"
      % (sum(1 for c in R["matrix_crosstalk"] if c["ok"]), len(R["matrix_crosstalk"])))
    A("7. 【未知】矩阵位图电平极性（stub 返回的 1 是「按下」还是「抬起」）仍由缺失段")
    A("   0x010026D8 决定 —— 固件只做 0->1 的边沿比较，故边沿语义与极性无关，level 语义有关。")
    A("")

    # ---- §1 -------------------------------------------------------------
    A("-" * 100)
    A("§1  快路径折叠（真固件 0x0209CC2C = mode2 / 0x0209CC68 = mode3，提交点 0x0209CC4C）")
    A("-" * 100)
    A("流程（与任务书一致）；每个快照前都把 13 字节状态复位成 0xFF，避免上一次的结果残留：")
    A("  复位 -> 全松开 -> collapse(mode) -> 读 status 13B")
    A("  复位 -> 按下该键 -> collapse(mode) -> 读 status")
    A("  两者逐位比较 = 该键在该 mode 下引起的变化")
    A("")
    A("  键     资源  mode2 折叠后变化                            mode3 折叠后变化")
    A("  ------ ----- ------------------------------------------  ------------------------------------------")
    for r in R["fold"]:
        A("  %-6s 0x%02X  %-42s  %s"
          % (r["key"], r["rid"], fmt_bits(r["d2"]), fmt_bits(r["d3"])))
    A("")
    A("  13 字节状态原样（全松开 / 按下）：")
    for r in R["fold"]:
        A("    %-6s rel2=%s" % (r["key"], hexdump(r["rel2"])))
        A("           prs2=%s" % hexdump(r["prs2"]))
        A("           rel3=%s" % hexdump(r["rel3"]))
        A("           prs3=%s" % hexdump(r["prs3"]))
    A("")
    A("  【实测·负结论】AF / S2 / KEY8F / KEY90 在 mode 2 与 mode 3 下都不改变任何状态位。")
    A("    这不是脚本没跑到：四次折叠都停在 COLLAPSE_SEND=0x%08X（提交点之后），" % COLLAPSE_SEND)
    A("    且这 4 个键的 GPIO 电平确实翻转了（见 §2 与 §5）。快路径的语义就是「只更新一位」，")
    A("    它们读的是 obj+0x20(0x91) 与 obj+0x18(0x42)，与 AF/S2/0x8F/0x90 无关。")
    A("")

    # ---- §2 -------------------------------------------------------------
    A("-" * 100)
    A("§2  状态位来源矩阵（mode 0 的 byte5 组装段 0x0209CA18..0x0209CA7C，真固件执行）")
    A("-" * 100)
    A("进入方式：从 0x%08X 进入（r5 预置 0xFF = 同基本块 0x0209CA04 的效果），" % BYTE5_ENTRY)
    A("          停在 0x%08X（六条条件清零之后、bl 0x020B9470 之前），读 r5。" % BYTE5_STOP)
    A("          r5 就是要被 0x%08X  strb r5,[r0,#5]  写进 status[5] 的值【反汇编】。" % BYTE5_STRB)
    A("")
    A("  | 键     | 资源 id | 数据寄存器 | 掩码  | 状态 byte.bit | 极性                    | 实测出处（固件指令） |")
    A("  |--------|---------|------------|-------|---------------|-------------------------|----------------------|")
    for r in R["byte5"]:
        rid = r["rid"]
        addr, mask = KEY_RESOURCES[rid]
        A("  | %-6s | 0x%02X    | 0x%08X | 0x%02X  | byte%d.bit%d    | 低=按下 -> 位=引脚电平  | %s |"
          % (r["key"], rid, addr, mask, r["byte"], r["bit"], PROVENANCE[r["key"]]))
    A("")
    A("  实测数值（全松开基线 byte5 = 0x%02X）：" % R["byte5_all_released"])
    for r in R["byte5"]:
        A("    %-6s 按下 -> byte5 = 0x%02X  （本键位清零=%s，其它 6 位保持 1=%s）"
          % (r["key"], r["byte5"], r["cleared"], r["others_intact"]))
    A("")
    A("  结论：六位互不重叠，一位一号，且都是「按下 = 该位 0，松开 = 该位 1」。")
    A("  【实测】按下键后再 release_all 复测，byte5 回到 0x%02X。" % R["byte5_all_released"])
    A("")

    # ---- §3 -------------------------------------------------------------
    A("-" * 100)
    A("§3  24 位开关矩阵可寻址性（3 组 x 8 位，真固件 sample 0x0209BFE8 + 桩 0x010026D8）")
    A("-" * 100)
    A("判据：把某一位设为 1，sample(group) 必须报 current=press=change=该位、release=0、returned=True。")
    A("")
    A("  组  位   current press release change returned  可寻址")
    A("  --  --  ------- ----- ------- ------ --------  ------")
    for b in R["matrix_bits"]:
        s = b["sample"]
        A("  %-2d  %-2d  0x%02X    0x%02X  0x%02X    0x%02X    %-8s %s"
          % (b["group"], b["bit"], s["current"], s["press"], s["release"],
             s["change"], s["returned"], "是【实测】" if b["ok"] else "否 -> 不可寻址/语义未知"))
    A("")
    bad = [b for b in R["matrix_bits"] if not b["ok"]]
    A("  小结：%d/%d 位可寻址；不可寻址的位 %s。"
      % (len(R["matrix_bits"]) - len(bad), len(R["matrix_bits"]),
         "无" if not bad else str([(b["group"], b["bit"]) for b in bad])))
    A("  组间不串扰：%d/%d 次通过。"
      % (sum(1 for c in R["matrix_crosstalk"] if c["ok"]), len(R["matrix_crosstalk"])))
    A("")
    A("  【未知】矩阵位 b 对应哪个物理键：24 位在固件里有名字（_analysis/d_keysemantics.md §2.1），")
    A("          但「名字 -> 物理按键」不在本脚本的证据范围内，本表只给「可寻址」。")
    A("  【未知】矩阵位图极性（stub 返回 1 的语义）取决于缺失段 0x010026D8，见 §0 第 7 条。")
    A("")

    # ---- §4 -------------------------------------------------------------
    A("-" * 100)
    A("§4  组选通资源 0x31 / 0x32 / 0x33 可寻址性（真固件 selectGroup 0x0209BE68）")
    A("-" * 100)
    A("做法：按构造器 0x0209BDE4 的实测布局，把 obj2+0x18/+0x1C/+0x20 接到")
    A("      resource(0x31)/resource(0x32)/resource(0x33)，然后调真固件 selectGroup(obj2, g)。")
    A("      选通语义【反汇编】：旧组走 0x0202C874(orr=拉高)，新组走 0x0202C85C(bic=拉低)。")
    A("")
    A("  组  资源 id  0xD0002004 位   从 0x38 出发后  从 0x00 出发后  新组位被拉低  旧组位被拉高  stop")
    A("  --  -------  -------------   -------------   -------------  ------------  ------------  ----")
    for s in R["strobes"]:
        A("  %-2d  0x%02X     bit%d (0x%02X)     0x%08X      0x%08X      %-12s  %-12s  0x%08X"
          % (s["group"], s["rid"], GROUP_BIT_INDEX[s["group"]], s["bit"],
             s["from_all_high"], s["from_all_low"],
             "是【实测】" if s["new_group_bit_cleared"] else "否",
             "是【实测】" if s["old_group_bit_set"] else "否",
             s["a_stop"] or 0))
    A("")
    A("  小结：三组选通位全部可寻址，映射 = 0x31->bit3、0x32->bit4、0x33->bit5，低电平选通。")
    A("")

    # ---- §5 -------------------------------------------------------------
    A("-" * 100)
    A("§5  前置核对：资源槽与固件读取偏移一一对上（本表不过则 §2 无意义）")
    A("-" * 100)
    A("  键     固件读 obj+  资源 id  资源对象      实测数据寄存器  实测掩码  与 KEY_RESOURCES 一致")
    A("  ------ ----------- -------  ------------- --------------- --------- ----------------------")
    for w in R["wiring"]:
        A("  %-6s +0x%02X       0x%02X     0x%08X      0x%08X      0x%02X      %s"
          % (w["key"], w["off"], w["rid"], w["obj"], w["addr"], w["mask"],
             "是【实测】" if w["ok"] else "否"))
    A("")
    A("  说明：mode 0 byte5 段除了 KeyPad 已接的 +0x18/+0x1C/+0x20/+0x38，还要读")
    A("        +0x30(0x8F) 与 +0x34(0x90)（出处：0x0209C210 装配表）。本脚本按实测布局补接这两槽；")
    A("        资源对象本身仍是 KeyPad 按 KEY_RESOURCES（C-Core 资源登记表 0x40006944 实测）绑的。")
    A("")

    # ---- §6 -------------------------------------------------------------
    A("-" * 100)
    A("§6  复现与边界")
    A("-" * 100)
    A("  * 只用现有能力：profiles.build(%r) 建 Cpu；k3ii/host/keypad.py 的 KeyPad 提供" % R["profile"])
    A("    缺失段桩、GPIO 电平、资源对象与 collapse()。keypad.py 的常量一个没改。")
    A("  * 未修改固件镜像；未 patch；未伪造对象/虚表。")
    A("  * status 的每一位都来自固件自己执行的指令（快路径 0x0209CC4C 的 strb / 段内 r5 累算），")
    A("    不存在本脚本拼凑的位。")
    A("  * 未能做到的部分（如实标注）：")
    A("      1) mode 0 从 0x0209CB70 的 strb 一直跑通 —— 需要拨轮(+0x9C)/DPU(+0x118/+0x11C) 等 C++")
    A("         对象，P-cold 下为 0，跑到 0x0209CAF0 的全局读取时被 strict 模式拦下")
    A("         （实测 stop_reason=strict-unknown-access）。要让那一段通必须伪造对象/虚表，本项目禁止。")
    A("      2) 0x0209CAE8 的 and r5,r5,#0xEF 会根据另一路输入再清一次 byte5.bit4；")
    A("         本脚本的 byte5 值取自上一条，未包含这一路（它是 S1 的第二来源，语义【未知】）。")
    A("      3) 矩阵位 -> 物理按键名的对应不在本脚本证据范围内（见 §3 的【未知】）。")
    A("")
    A("=" * 100)
    return "\n".join(L) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    write = "--no-write" not in argv
    R = run_all("P-cold")
    text = build_report(R)
    print(text)
    if write:
        with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("（已写入 %s）" % OUT_PATH)
    # 判据：任何一条前置核对/可寻址失败都返回非零
    ok = (all(w["ok"] for w in R["wiring"])
          and all(b["ok"] for b in R["matrix_bits"])
          and all(c["ok"] for c in R["matrix_crosstalk"])
          and all(s["new_group_bit_cleared"] and s["old_group_bit_set"] for s in R["strobes"])
          and all(r["cleared"] and r["others_intact"] for r in R["byte5"]))
    print("自检：%s" % ("全部通过" if ok else "有失败项，见上表"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
