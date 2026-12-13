#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m33d / E50：把 SVC 转到固件自己的向量入口 0x08（用正确的 LR = SVC+4）。

不用 svc_entry="vector" 的原因：engine 在 vector 模式写 LR=pc+4（此时 pc 已越过 SVC），
比真机多 4 —— m33 实测 vector 模式第 1 个 SVC 后就走飞（final pc=0x37A8）。
这里用 svc_entry="lr_pc" 让 engine 写正确的 LR=pc，再由我们的 intr 钩子把 PC 改到 0x08。

背景：secondcore 默认 svc_entry="lr_pc" 把 SVC 直接投到分派器 0x020B4EC4，这是**模拟器偏离**
（真机 MMU 开之后向量区 XN，SVC 取指会失败）。E48 已证明只清 XN 位就能执行低端向量；
本实验把同一手段用到 SVC：清 XN 后让固件自己的 0x08 向量入口跑，看它能不能完成分派。

对照：同样条件跑 svc_entry="lr_pc"（直投），比较里程碑与执行条数是否一致。
"""
import collections
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from unicorn import UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SPSR)

from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot

IMAGE = ROOT / "_analysis" / "p0_image.bin"
OUT = ROOT / "_analysis" / "m33d_result.json"
TTBR = 0x40000000
SVC_VECTOR_ENTRY = 0x00000008     # ldr pc,[pc,#0x18] -> 0x28 -> 0x377C
SVC_HANDLER = 0x0000377C          # 固件自己的 SVC 入口（push {r0,r1}; mrs r1,spsr; ...）
DISPATCH = 0x020B4EC4             # 直投模式的目标


def build_host():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    return cpu


def run_case(host, value, mode, max_ins=520_000):
    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000,
                         svc_entry=("lr_pc" if mode == "vector" else mode))
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "patched": None,
          "handler_hits": 0, "dispatch_hits": 0, "intr": [],
          "ms": {}, "ms_order": []}
    milestone = dict(core2boot.MILESTONES)

    def on_code(u, address, size, user):
        st["n"] += 1
        if address == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4, "little"))
                st["delivered"] = True
        if address == 0x020B4D48 and st["patched"] is None:
            e0 = int.from_bytes(bytes(u.mem_read(TTBR, 4)), "little")
            u.mem_write(TTBR, (e0 & ~0x10).to_bytes(4, "little"))
            st["patched"] = "0x%08X -> 0x%08X" % (e0, e0 & ~0x10)
        if address == SVC_HANDLER:
            st["handler_hits"] += 1
        if address == DISPATCH:
            st["dispatch_hits"] += 1
        if address in milestone and address not in st["ms"]:
            st["ms"][address] = st["n"]
            st["ms_order"].append(address)
        if st["n"] >= max_ins:
            u.emu_stop()

    def on_intr(u, intno, user):
        pc_now = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        st["intr"].append((intno, pc_now, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF))
        if mode == "vector" and intno == 2:
            # 只在低 ITCM 的 SVC 处理器**已装载**之后才重定向（m33b 的教训：早期是零区）
            try:
                first = int.from_bytes(bytes(u.mem_read(SVC_HANDLER, 4)), "little")
            except Exception:
                first = 0
            if first:
                # engine 已写好 CPSR=SVC 模式、SPSR=old、LR=PC（pc 已越过 SVC 指令）
                u.reg_write(UC_ARM_REG_PC, SVC_VECTOR_ENTRY)
                st["redirected"] = st.get("redirected", 0) + 1
                st["first_svc_loaded_at"] = st.get("first_svc_loaded_at", st["n"])
            else:
                st["skipped_zero"] = st.get("skipped_zero", 0) + 1
        if len(st["intr"]) > 30:
            u.emu_stop()

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc.pc = core2boot.ENTRY
    reason = "count"
    t0 = time.time()
    while st["n"] < max_ins and (time.time() - t0) < 120:
        r = sc.run(max_ins=100_000, timeout_s=30.0)
        if r["reason"] != "count" or r["guard"]:
            reason = r["reason"]
            break
    st["reason"] = reason
    st["svc"] = dict(sc.svc)
    st["unknown_intr"] = repr(getattr(sc, "unknown_intr", None))
    st["ms"] = {a: st["ms"][a] for a in st["ms_order"]}
    st["final_pc"] = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    return st


def main():
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d (%.1fs)" % (host.ins, time.time() - t0), flush=True)
    value = core2boot.host_handoff(host)

    out = {}
    for mode in ("lr_pc", "vector"):
        t1 = time.time()
        st = run_case(host, value, mode)
        out[mode] = st
        print("\n=== svc_entry=%s（%.1fs）===" % (mode, time.time() - t1), flush=True)
        print("ins=%d reason=%r patched=%s final_pc=0x%08X"
              % (st["n"], st["reason"], st["patched"], st["final_pc"]), flush=True)
        print("SVC 计数=%r  固件 SVC 入口(0x377C) 命中=%d  直投分派器(0x020B4EC4) 命中=%d  重定向=%d"
              % (st["svc"], st["handler_hits"], st["dispatch_hits"], st.get("redirected", 0)), flush=True)
        print("里程碑：%r" % ({"0x%08X" % a: st["ms"][a] for a in st["ms_order"]},), flush=True)
        print("异常（前 8）：%r" % (st["intr"][:8],), flush=True)
        print("unknown_intr=%s" % st["unknown_intr"], flush=True)

    same_ms = out["lr_pc"]["ms"] == out["vector"]["ms"]
    print("\n两模式里程碑是否完全相同：%s" % same_ms, flush=True)
    OUT.write_text(json.dumps({"cases": out, "same_milestones": same_ms},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print("结果已写 %s（%.1fs）" % (OUT, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())