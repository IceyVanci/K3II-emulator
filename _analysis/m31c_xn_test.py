#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m31c: 判因 —— 第二核低 1 MB 到底是 AP 挡住还是 XN 挡住？

A 段：不投递，跑到第一次 prefetch abort（418,334 条），当场 dump 页表 L1[0] 等项并解码；
B 段：**只在运行期内存里**把 L1[0] 的 XN 位清掉（不动镜像），再按 ARM 语义投递 pabt，
      看固件自己的处理器（0x3764 -> mov r0,lr ; bl 0x0100F7F8 ; b .）能否被执行、
      它写了什么（可能是 Fatal 文案的输出通路）。

说明：B 段是**假设检验**（证明 XN 是唯一阻塞点），不是真机语义。
"""
import collections
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (UC_ARM_REG_C1_C0_2, UC_ARM_REG_CPSR, UC_ARM_REG_LR,
                               UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_SPSR)

from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot

IMAGE = ROOT / "_analysis" / "p0_image.bin"
OUT = ROOT / "_analysis" / "m31c_result.json"
TTBR = 0x40000000


def build_host():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    return cpu


def u32(uc, a):
    try:
        return int.from_bytes(bytes(uc.mem_read(a, 4)), "little")
    except Exception:
        return None


def decode_section(e):
    if e is None:
        return None
    return {
        "raw": "0x%08X" % e,
        "type": e & 3,
        "base": "0x%08X" % ((e >> 20) << 20),
        "ap": (e >> 10) & 3,
        "xn": (e >> 4) & 1,
        "domain": (e >> 5) & 0xF,
        "tex": (e >> 12) & 7,
        "c": (e >> 3) & 1,
        "b": (e >> 2) & 1,
    }


def dump_l1(uc, idxs):
    rows = []
    for i in idxs:
        e = u32(uc, TTBR + i * 4)
        rows.append({"l1_index": i, "va_range": "0x%08X" % (i << 20), "decoded": decode_section(e)})
    return rows


def make_core(host, value):
    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    return sc


def run_to_fault(host, value, max_ins=700_000):
    sc = make_core(host, value)
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "fault": None}
    seen = {"stop": False}

    def on_code(u, address, size, user):
        st["n"] += 1
        if address == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4, "little"))
                st["delivered"] = True
        if st["n"] >= max_ins:
            u.emu_stop()

    def on_intr(u, intno, user):
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        st["fault"] = {"intno": intno, "pc": pc,
                       "cpsr": u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
                       "sp": u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                       "lr": u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF}
        u.emu_stop()

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc.pc = core2boot.ENTRY
    t0 = time.time()
    while st["fault"] is None and st["n"] < max_ins and (time.time() - t0) < 120:
        r = sc.run(max_ins=100_000, timeout_s=30.0)
        if r["reason"] != "count" or r["guard"]:
            break
    return sc, st


def main():
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d (%.1fs)" % (host.ins, time.time() - t0), flush=True)
    value = core2boot.host_handoff(host)
    print("[host] handoff=0x%08X" % (value or 0), flush=True)

    # ---- A 段 ----
    sc, st = run_to_fault(host, value)
    uc = sc.uc
    sctlr = uc.reg_read(UC_ARM_REG_C1_C0_2) & 0xFFFFFFFF
    l1 = dump_l1(uc, [0, 1, 16, 32, 33, 0x100, 0x101, 0x400, 0xC00])
    print("\n[A] 到达首次异常：%r" % (st["fault"],), flush=True)
    print("[A] SCTLR=0x%08X  M=%d  V=%d" % (sctlr, (sctlr >> 0) & 1, (sctlr >> 13) & 1), flush=True)
    for row in l1:
        d = row["decoded"]
        print("[A] L1[0x%03X] VA %s -> %s  type=%d base=%s AP=%d XN=%d dom=%d TEX=%d C=%d B=%d"
              % (row["l1_index"], row["va_range"], d["raw"], d["type"], d["base"],
                 d["ap"], d["xn"], d["domain"], d["tex"], d["c"], d["b"]), flush=True)

    # ---- B 段：清 XN 再投递 ----
    sc2, st2 = run_to_fault(host, value)
    uc2 = sc2.uc
    e0 = u32(uc2, TTBR)
    print("\n[B] 投递前 L1[0]=0x%08X" % (e0 or 0), flush=True)
    patched = (e0 & ~0x10) if e0 is not None else None
    uc2.mem_write(TTBR, patched.to_bytes(4, "little"))
    e0b = u32(uc2, TTBR)
    print("[B] 运行期改写 XN=0：L1[0]=0x%08X" % (e0b or 0), flush=True)

    st = {"n": 0, "spin": 0, "delivered": False, "fatal_seen": False, "stop": False,
          "seq": [], "writes": collections.Counter(), "wsamples": [],
          "intr": [], "loop": None, "low_cnt": collections.Counter()}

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
                if st["loop"] is None and st["low_cnt"][address] >= 200:
                    st["loop"] = address
                    st["stop"] = True
                    u.emu_stop()

    def on_intr(u, intno, user):
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
        if not st["fatal_seen"]:
            st["fatal_seen"] = True
            # 按 ARM 语义手工投递：abort 模式、SPSR 保存旧 CPSR、LR=pc+4、PC=0x0C 处的向量入口
            # 0x0C 是 ldr pc,[pc,#0x18] -> 取 0x2C 处的 0x3764；这里直接给最终目标，
            # 因为 0x0C 本身也在 XN 段里（先走 0x0C 会再 fault，见 m31b）。
            old = cpsr
            u.reg_write(UC_ARM_REG_CPSR, (old & ~0x1F) | 0x17 | 0xC0)
            try:
                u.reg_write(UC_ARM_REG_SPSR, old)
            except Exception:
                pass
            u.reg_write(UC_ARM_REG_LR, (pc + 4) & 0xFFFFFFFF)
            u.reg_write(UC_ARM_REG_PC, 0x3764)
            st["fatal_at"] = {"pc": pc, "cpsr": old}
        else:
            st["intr"].append({"intno": intno, "pc": pc, "cpsr": cpsr,
                               "sp": u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                               "lr": u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF})
            if len(st["intr"]) > 20:
                st["stop"] = True
                u.emu_stop()

    def on_write(u, access, address, size, val, user):
        if st["fatal_seen"]:
            st["writes"][address] += 1
            if len(st["wsamples"]) < 60:
                st["wsamples"].append([address, size, val & 0xFFFFFFFF])

    uc2.hook_add(UC_HOOK_CODE, on_code)
    uc2.hook_add(UC_HOOK_INTR, on_intr)
    uc2.hook_add(UC_HOOK_MEM_WRITE, on_write)
    sc2.reset()
    uc2.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc2.pc = core2boot.ENTRY

    reason = "count"
    stalls = 0
    t1 = time.time()
    while st["n"] < 1_200_000 and not st["stop"] and (time.time() - t1) < 90:
        before = st["n"]
        r = sc2.run(max_ins=50_000, timeout_s=30.0)
        if r["reason"] != "count" or r["guard"]:
            reason = r["reason"]
            break
        if st["n"] == before:
            stalls += 1
            if stalls >= 4:
                reason = "no-progress"
                break
        else:
            stalls = 0
    if time.time() - t1 >= 90:
        reason = "wall-cap"

    print("\n[B] 结果：reason=%r ins=%d fatal=%s intr=%d loop=%s"
          % (reason, st["n"], st["fatal_seen"], len(st["intr"]),
             ("0x%08X" % st["loop"]) if st["loop"] else None), flush=True)
    print("[B] 序列（前 80）：", flush=True)
    for a, c in st["seq"][:80]:
        print("    0x%08X  cpsr=0x%08X  mode=0x%02X" % (a, c, c & 0x1F), flush=True)
    print("[B] 异常：%r" % (st["intr"][:10],), flush=True)
    print("[B] 写的地址 top：%r" % (st["writes"].most_common(15),), flush=True)
    print("[B] 写样本：%r" % (st["wsamples"][:30],), flush=True)
    print("[B] 末状态 pc=0x%08X cpsr=0x%08X sp=0x%08X"
          % (uc2.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
             uc2.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
             uc2.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF), flush=True)

    res = {
        "sctlr": "0x%08X" % sctlr,
        "fault_a": st2["fault"] if st2.get("fault") else None,
        "l1": l1,
        "patched_l1_0": "0x%08X" % e0b if e0b is not None else None,
        "b": {"reason": reason, "ins": st["n"], "fatal_at": st.get("fatal_at"),
              "seq": st["seq"][:200], "intr": st["intr"][:20], "loop": st["loop"],
              "writes_top": st["writes"].most_common(30), "wsamples": st["wsamples"][:60]},
        "elapsed_s": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n结果已写 %s（%.1fs）" % (OUT, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
