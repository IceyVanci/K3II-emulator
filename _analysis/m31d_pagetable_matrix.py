#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m31d: 在真实第二核上做「页表补丁矩阵」—— 定位 prefetch abort 后取指失败的真正原因。

背景：m31b 实测把 pabt 投递到 0x3764（abort 模式）后，取指仍然 prefetch abort；
m31c 清 XN 位无效。这里逐项改 L1[0]（只在运行期内存里，不动镜像/文件），
看哪一项才让固件自己的致命处理器真正被执行。

变体（L1[0] 值）：
  0x912 原样（AP=2 XN=1 dom8）        —— 已知失败（对照）
  0x902 AP=2 XN=0 dom8                —— 已知失败（m31c）
  0xD12 AP=3 XN=1 dom8                —— 测 XN 是否被执行
  0xD02 AP=3 XN=0 dom8                —— 测 AP 是否为唯一阻塞
  0x712 **AP=1** XN=1 dom8            —— 测 AP=1 是否挡（E54 更正：原标「AP=2 dom0」是标错）
  0x702 **AP=1** XN=0 dom8
每例记录：投递后 0x3764 是否被执行、执行到哪些地址、内存写、最终 PC。

【E54 更正 · 2026-12-15】原注释把 0x712/0x702 写成「AP=2 dom0」是错的：
  (0x712 >> 10) & 3 = 1（AP=1 UNO_SRW），(0x712 >> 5) & 0xF = 8（dom8 client）。
  所以本矩阵没有测到 domain 对照；它只证明「abort 模式（特权）下 AP=1/2/3 都允许特权取指，XN=1 一律拒」。
  domain manager(dom0)/client(dom8) 与 AP=2=用户只读 的真相见 _analysis/m41_report.md §2–§3。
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
                               UC_ARM_REG_SP, UC_ARM_REG_SPSR)

from k3ii.engine import secondcore as SC2
from k3ii.host import core2boot

IMAGE = ROOT / "_analysis" / "p0_image.bin"
OUT = ROOT / "_analysis" / "m31d_result.json"
TTBR = 0x40000000
VARIANTS = [
    ("orig AP2 XN1 dom8", 0x912),
    ("AP2 XN0 dom8", 0x902),
    ("AP3 XN1 dom8", 0xD12),
    ("AP3 XN0 dom8", 0xD02),
    ("AP1 XN1 dom8 (E54 更正；原标 AP2 dom0)", 0x712),
    ("AP1 XN0 dom8 (E54 更正；原标 AP2 dom0)", 0x702),
]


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


def one_case(host, value, tag, l1v):
    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "fatal_seen": False, "stop": False,
          "seq": [], "writes": collections.Counter(), "wsamples": [],
          "intr": [], "handler_hit": 0, "patched": None}

    def on_code(u, address, size, user):
        st["n"] += 1
        if address == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4, "little"))
                st["delivered"] = True
        if st["fatal_seen"]:
            if address == 0x3764:
                st["handler_hit"] += 1
            if len(st["seq"]) < 200:
                st["seq"].append([address, u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF])
            if st["handler_hit"] >= 50:
                st["stop"] = True
                u.emu_stop()

    def on_intr(u, intno, user):
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
        if not st["fatal_seen"]:
            st["fatal_seen"] = True
            # 运行期补丁（只在 Unicorn 内存里）
            uc.mem_write(TTBR, l1v.to_bytes(4, "little"))
            st["patched"] = "0x%08X" % (u32(uc, TTBR) or 0)
            # 手工按 ARM 语义投递：abort 模式、SPSR<-旧 CPSR、LR<-pc+4、PC<-0x3764
            u.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | 0x17 | 0xC0)
            try:
                u.reg_write(UC_ARM_REG_SPSR, cpsr)
            except Exception:
                pass
            u.reg_write(UC_ARM_REG_LR, (pc + 4) & 0xFFFFFFFF)
            u.reg_write(UC_ARM_REG_PC, 0x3764)
        else:
            st["intr"].append({"intno": intno, "pc": pc, "cpsr": cpsr})
            if len(st["intr"]) > 20:
                st["stop"] = True
                u.emu_stop()

    def on_write(u, access, address, size, val, user):
        if st["fatal_seen"]:
            st["writes"][address] += 1
            if len(st["wsamples"]) < 40:
                st["wsamples"].append([address, size, val & 0xFFFFFFFF])

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc.pc = core2boot.ENTRY
    reason = "count"
    stalls = 0
    t0 = time.time()
    while st["n"] < 900_000 and not st["stop"] and (time.time() - t0) < 60:
        before = st["n"]
        r = sc.run(max_ins=50_000, timeout_s=30.0)
        if r["reason"] != "count" or r["guard"]:
            reason = r["reason"]
            break
        if st["n"] == before:
            stalls += 1
            if stalls >= 3:
                reason = "no-progress"
                break
        else:
            stalls = 0
    ok = st["handler_hit"] > 0
    print("[%-20s] L1[0]->%s  handler_hit=%d  intr=%d  停在 0x%08X  %s"
          % (tag, st["patched"], st["handler_hit"], len(st["intr"]),
             uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
             "**固件处理器被执行**" if ok else "取指仍失败"), flush=True)
    if ok:
        print("    序列前 30：%r" % ([(hex(a), hex(c & 0x1F)) for a, c in st["seq"][:30]],), flush=True)
        print("    内存写 top：%r" % (st["writes"].most_common(10),), flush=True)
        print("    写样本：%r" % (st["wsamples"][:20],), flush=True)
    return {"tag": tag, "l1": "0x%08X" % l1v, "handler_hit": st["handler_hit"],
            "intr": st["intr"][:12], "seq": st["seq"][:80],
            "writes_top": st["writes"].most_common(20), "reason": reason,
            "final_pc": uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF}


def main():
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d (%.1fs)" % (host.ins, time.time() - t0), flush=True)
    value = core2boot.host_handoff(host)
    print("[host] handoff=0x%08X" % (value or 0), flush=True)
    res = []
    for tag, l1v in VARIANTS:
        res.append(one_case(host, value, tag, l1v))
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n结果已写 %s（%.1fs）" % (OUT, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
