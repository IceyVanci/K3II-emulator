#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m31b: 把 prefetch abort 按 ARM 语义投递给第二核自己的向量，**执行固件的致命处理器**。

与 m31 的差别：外层循环有真正的停止条件（循环检测 / 异常次数 / 无进展 / 墙钟上限），
因此即使投递后立刻再 fault（栈没初始化之类）也不会卡死，而是把"投递-再 fault"的循环如实记下来。
"""
import collections
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_SPSR)

from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot

IMAGE = ROOT / "_analysis" / "p0_image.bin"
OUT = ROOT / "_analysis" / "m31b_result.json"


def build_host():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    return cpu


def sp_bank(u, mode):
    old = u.reg_read(UC_ARM_REG_CPSR)
    u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | mode | 0xC0)
    v = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
    u.reg_write(UC_ARM_REG_CPSR, old)
    return v


def disasm(u, addr, n_ins):
    try:
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
        raw = bytes(u.mem_read(addr, n_ins * 4))
        out = []
        for ins in md.disasm(raw, addr):
            out.append("0x%08X  %-8s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
        return out
    except Exception as e:
        return ["<disasm failed: %r>" % (e,)]


def hexdump(u, addr, n_words):
    out = []
    try:
        raw = bytes(u.mem_read(addr, n_words * 4))
    except Exception as e:
        return ["<%r>" % (e,)]
    for i in range(n_words):
        w = int.from_bytes(raw[i * 4:i * 4 + 4], "little")
        out.append("0x%08X: %08X" % (addr + i * 4, w))
    return out


def main(max_ins=800_000, chunk=50_000, wall_cap=200.0):
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d stop=%r (%.1fs)" % (host.ins, host._stop_reason, time.time() - t0), flush=True)
    value = core2boot.host_handoff(host)
    print("[host] handoff=0x%08X" % (value or 0), flush=True)
    if value is None:
        return 1

    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="exc")
    uc = sc.uc
    st = {
        "n": 0, "spin": 0, "delivered": False, "fatal_seen": False, "stop": False,
        "seq": [], "low_cnt": collections.Counter(), "loop_pc": None,
        "intr": [], "writes": collections.Counter(), "write_samples": [],
    }

    def on_code(u, address, size, user):
        st["n"] += 1
        if address == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4, "little"))
                st["delivered"] = True
        if st["fatal_seen"]:
            if len(st["seq"]) < 300:
                st["seq"].append([address, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF])
            if address < 0x4000:
                st["low_cnt"][address] += 1
                if st["loop_pc"] is None and st["low_cnt"][address] >= 200:
                    st["loop_pc"] = address
                    st["stop"] = True
                    u.emu_stop()

    def on_intr(u, intno, user):
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
        sp = u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF
        lr = u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF
        if intno == 3 and not st["fatal_seen"]:
            st["fatal_seen"] = True
            st["fatal_at"] = {"intno": intno, "pc": pc, "cpsr": cpsr, "sp": sp, "lr": lr,
                              "spsr": u.reg_read(UC_ARM_REG_SPSR) & 0xFFFFFFFF}
        if st["fatal_seen"]:
            st["intr"].append({"n": st["n"], "intno": intno, "pc": pc, "cpsr": cpsr, "sp": sp, "lr": lr})
            if len(st["intr"]) >= 40:
                st["stop"] = True
                u.emu_stop()

    def on_write(u, access, address, size, val, user):
        if st["fatal_seen"]:
            st["writes"][address] += 1
            if len(st["write_samples"]) < 80:
                st["write_samples"].append([address, size, val & 0xFFFFFFFF])

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc.pc = core2boot.ENTRY

    reason = "count"
    stalls = 0
    while st["n"] < max_ins and not st["stop"] and (time.time() - t0) < wall_cap:
        before = st["n"]
        r = sc.run(max_ins=chunk, timeout_s=30.0)
        print("[chunk] n=%d fatal=%s intr=%d (%.1fs)"
              % (st["n"], st["fatal_seen"], len(st["intr"]), time.time() - t0), flush=True)
        if r["reason"] != "count":
            reason = r["reason"]
            break
        if r["guard"]:
            reason = "pc-guard"
            break
        if st["n"] == before:
            stalls += 1
            if stalls >= 4:
                reason = "no-progress"
                break
        else:
            stalls = 0
    if time.time() - t0 >= wall_cap:
        reason = "wall-cap"

    res = {
        "ok": True, "value": value, "ins": st["n"], "reason": reason,
        "delivered": st["delivered"], "fatal": st.get("fatal_at"),
        "seq": st["seq"][:120], "loop_pc": st["loop_pc"],
        "loop_hits": st["low_cnt"][st["loop_pc"]] if st["loop_pc"] else None,
        "intr": st["intr"][:40],
        "unknown_intr": repr(getattr(sc, "unknown_intr", None)),
        "svc": dict(sc.svc), "writes_top": st["writes"].most_common(20),
        "write_samples": st["write_samples"][:40],
        "final_pc": uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
        "final_cpsr": uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
        "final_sp": uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
        "sp_banks": {m: sp_bank(uc, m) for m in (0x11, 0x12, 0x13, 0x17, 0x1B, 0x1F)},
        "vector_table": hexdump(uc, 0x0, 16),
        "vec_disasm": disasm(uc, 0x0, 16),
        "handler_3760": hexdump(uc, 0x3760, 24),
        "handler_3760_disasm": disasm(uc, 0x3760, 24),
        "handler_3640_disasm": disasm(uc, 0x3640, 12),
        "elapsed_s": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    print("\n==== 结果 ====", flush=True)
    print("ins=%d reason=%r elapsed=%.1fs" % (st["n"], reason, res["elapsed_s"]), flush=True)
    f = res["fatal"]
    if f:
        print("首次 pabt: pc=0x%08X cpsr=0x%08X sp=0x%08X lr=0x%08X spsr=0x%08X"
              % (f["pc"], f["cpsr"], f["sp"], f["lr"], f["spsr"]), flush=True)
    else:
        print("**没有 pabt**", flush=True)
    if res["loop_pc"]:
        print("**原地循环** pc=0x%08X（>=200 次）" % res["loop_pc"], flush=True)
    print("异常序列：", flush=True)
    for x in res["intr"][:20]:
        print("   n=%-7d intno=%d pc=0x%08X cpsr=0x%08X sp=0x%08X lr=0x%08X"
              % (x["n"], x["intno"], x["pc"], x["cpsr"], x["sp"], x["lr"]), flush=True)
    print("SP 分模式：%s" % {hex(k): hex(v) for k, v in res["sp_banks"].items()}, flush=True)
    print("向量表：", flush=True)
    for line in res["vec_disasm"]:
        print("   " + line, flush=True)
    print("0x3760 处理器：", flush=True)
    for line in res["handler_3760_disasm"][:16]:
        print("   " + line, flush=True)
    print("结果已写 %s" % OUT, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
