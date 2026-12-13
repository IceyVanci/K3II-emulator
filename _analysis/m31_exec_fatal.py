#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m31: 把 prefetch abort 按 ARM 语义投递给第二核自己的向量，**执行固件的致命处理器**。

E47 之前只做到"如实报告固件会打印什么"（建模）；本实验把异常真的投递进去
（SecondCore 的 svc_entry="exc" 路径：pabt -> 0x3764，mode=0x17，lr=pc+4），
观察固件自己的处理器到底执行了什么、写了什么、是不是 b . 死循环。

输出：终端摘要 + _analysis/m31_result.json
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
OUT = ROOT / "_analysis" / "m31_result.json"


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


def hexdump(u, addr, n_words):
    out = []
    try:
        raw = bytes(u.mem_read(addr, n_words * 4))
    except Exception as e:
        return ["<%s>" % e]
    for i in range(n_words):
        w = int.from_bytes(raw[i * 4:i * 4 + 4], "little")
        out.append("0x%08X: %08X" % (addr + i * 4, w))
    return out


def main(max_ins=2_000_000):
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d stop=%r (%.1fs)" % (host.ins, host._stop_reason, time.time() - t0))
    value = core2boot.host_handoff(host)
    print("[host] handoff=0x%08X" % (value or 0))
    if value is None:
        print("[host] 没有交班字，退出")
        return 1

    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="exc")
    uc = sc.uc

    st = {
        "n": 0, "spin": 0, "delivered": False, "fatal_seen": False,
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
            if len(st["seq"]) < 120:
                st["seq"].append((address, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
            if address < 0x4000:
                st["low_cnt"][address] += 1
                if st["loop_pc"] is None and st["low_cnt"][address] >= 300:
                    st["loop_pc"] = address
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
            st["intr"].append({"intno": intno, "pc": pc, "cpsr": cpsr, "sp": sp, "lr": lr})
            if len(st["intr"]) > 60:
                u.emu_stop()

    def on_write(u, access, address, size, val, user):
        if st["fatal_seen"]:
            st["writes"][address] += 1
            if len(st["write_samples"]) < 120:
                st["write_samples"].append([address, size, val & 0xFFFFFFFF])

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
    uc.hook_add(UC_HOOK_MEM_WRITE, lambda *a: True)  # 保留：确保写钩子不退订

    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc.pc = core2boot.ENTRY

    reason = "count"
    while st["n"] < max_ins:
        r = sc.run(max_ins=100_000, timeout_s=60.0)
        if r["reason"] != "count":
            reason = r["reason"]
            break
        if r["guard"]:
            reason = "pc-guard"
            break

    cpsr_final = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
    res = {
        "ok": True,
        "value": value,
        "ins": st["n"],
        "reason": reason,
        "delivered": st["delivered"],
        "fatal": st.get("fatal_at"),
        "seq": st["seq"][:60],
        "loop_pc": st["loop_pc"],
        "loop_hits": st["low_cnt"][st["loop_pc"]] if st["loop_pc"] else None,
        "intr": st["intr"][:45],
        "unknown_intr": getattr(sc, "unknown_intr", None),
        "svc": dict(sc.svc),
        "writes_top": st["writes"].most_common(25),
        "write_samples": st["write_samples"][:60],
        "final_pc": uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
        "final_cpsr": cpsr_final,
        "final_sp": uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
        "sp_banks": {m: sp_bank(uc, m) for m in (0x11, 0x12, 0x13, 0x17, 0x1B, 0x1F)},
        "vector_table": hexdump(uc, 0x0, 16),
        "handler_window_3760": hexdump(uc, 0x3760, 24),
        "handler_window_3640": hexdump(uc, 0x3640, 16),
        "vectors_02000000": hexdump(uc, 0x02000000, 8),
        "elapsed_s": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    print("\n==== 结果 ====")
    print("ins=%d reason=%r delivered=%s elapsed=%.1fs" % (st["n"], reason, st["delivered"], time.time() - t0))
    f = res["fatal"]
    if f is None:
        print("**没有观测到 intno=3（prefetch abort）** —— 见未知异常：%r" % (res["unknown_intr"],))
    else:
        print("首次 prefetch abort: pc=0x%08X cpsr=0x%08X sp=0x%08X lr=0x%08X spsr=0x%08X"
              % (f["pc"], f["cpsr"], f["sp"], f["lr"], f["spsr"]))
    if st["loop_pc"] is not None:
        print("**处理器进入原地循环**：pc=0x%08X 出现 >=300 次（b .）" % st["loop_pc"])
    print("后续异常 %d 条：%r" % (len(res["intr"]), [(x["intno"], "0x%08X" % x["pc"]) for x in res["intr"][:8]]))
    print("fatal 之后的指令序列（前 40 条）：")
    for a, c in res["seq"][:40]:
        print("   0x%08X  cpsr=0x%08X  mode=0x%02X" % (a, c, c & 0x1F))
    print("内存写 top：%r" % (res["writes_top"][:12],))
    print("SP 分模式：%s" % {hex(k): hex(v) for k, v in res["sp_banks"].items()})
    print("向量表 0x00-0x3C：%r" % (res["vector_table"],))
    print("0x3760 窗口：%r" % (res["handler_window_3760"],))
    print("0x3640 窗口：%r" % (res["handler_window_3640"],))
    print("结果已写 %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
