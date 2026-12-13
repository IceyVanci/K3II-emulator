#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m34 / E52：给 CP15 c7 的 cache 维护补「完成」语义，再看固件自己的 SVC 向量能不能跑通。

E50 定位：清 XN 后向量路径能进 0x377C，但 SVC 6..0x10 的 cache 维护卡在
  0x381C  mrc p15,0,apsr,c7,c10,3 ; bne 0x381C
（Unicorn 不置完成位）。本实验把这两个等待循环按"已经完成"处理（跳过 mrc 并置 Z=1），
看固件自己的 SVC 分派链能不能跑起来。**这是补语义的宿主辅助，必须显式标注。**

对照：同条件直投（svc_entry="lr_pc"，不补语义）。
"""
import collections
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from unicorn import UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC)

from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot

IMAGE = ROOT / "_analysis" / "p0_image.bin"
OUT = ROOT / "_analysis" / "m34_result.json"
TTBR = 0x40000000
SVC_VEC = 0x00000008
SVC_HANDLER = 0x0000377C
DISPATCH = 0x020B4EC4
WAIT_LOOPS = (0x381C, 0x3834)          # mrc p15,0,apsr,c7,...; bne 自身
Z_BIT = 0x40000000


def build_host():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    return cpu


def run_case(host, value, mode, max_ins=520_000):
    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "patched": None,
          "svc_redirected": 0, "handler_hits": 0, "dispatch_hits": 0,
          "wait_assists": collections.Counter(), "intr": [], "ms": {}, "ms_order": []}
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
        if mode == "vector":
            if address in WAIT_LOOPS:
                # 补语义：把 mrc 视为"已完成"（跳过它并置 Z=1，于是下一条 bne 不跳）
                u.reg_write(UC_ARM_REG_CPSR, u.reg_read(UC_ARM_REG_CPSR) | Z_BIT)
                u.reg_write(UC_ARM_REG_PC, address + 4)
                st["wait_assists"][address] += 1
                return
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
        st["intr"].append((intno, pc_now))
        if mode == "vector" and intno == 2:
            # engine 的 lr_pc 分支已写好 CPSR=SVC 模式、SPSR、LR=svc+4；这里只改 PC 到向量入口
            u.reg_write(UC_ARM_REG_PC, SVC_VEC)
            st["svc_redirected"] += 1
        if len(st["intr"]) > 40:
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
    st["final_cpsr"] = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
    st["intr"] = st["intr"][:12]
    st["wait_assists"] = dict(st["wait_assists"])
    return st


def main():
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d (%.1fs)" % (host.ins, time.time() - t0), flush=True)
    value = core2boot.handoff = core2boot.host_handoff(host)
    out = {}
    for mode in ("direct", "vector"):
        t1 = time.time()
        st = run_case(host, value, mode)
        out[mode] = st
        print("\n=== mode=%s（%.1fs）===" % (mode, time.time() - t1), flush=True)
        print("ins=%d reason=%r patched=%s final_pc=0x%08X cpsr=0x%08X"
              % (st["n"], st["reason"], st["patched"], st["final_pc"], st["final_cpsr"]), flush=True)
        print("SVC=%r 重定向=%d 固件入口(0x377C)=%d 分派器(0x020B4EC4)=%d 补语义=%r"
              % (st["svc"], st["svc_redirected"], st["handler_hits"], st["dispatch_hits"],
                 st["wait_assists"]), flush=True)
        print("里程碑：%r" % ({"0x%08X" % a: st["ms"][a] for a in st["ms_order"]},), flush=True)
        print("异常：%r  unknown_intr=%s" % (st["intr"][:6], st["unknown_intr"]), flush=True)
    OUT.write_text(json.dumps({"cases": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n结果已写 %s（%.1fs）" % (OUT, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
