#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""m31i: 只清 XN 位（运行期一个 bit），从**真正的向量入口 0x0C** 投递 pabt，
然后抓固件致命处理器到底往哪写了什么 —— 目标是把 E46 的"文案"升级成"实际执行输出"。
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
OUT = ROOT / "_analysis" / "m31i_result.json"
TTBR = 0x40000000
UART_LO, UART_HI = 0x30080000, 0x30081000


def build_host():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    return cpu


def disasm(uc, addr, n):
    try:
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
        raw = bytes(uc.mem_read(addr, n * 4))
        return ["0x%08X  %-8s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str)
                for i in md.disasm(raw, addr)]
    except Exception as e:
        return ["<disasm failed %r>" % (e,)]


def main():
    t0 = time.time()
    host = build_host()
    print("[host] ins=%d (%.1fs)" % (host.ins, time.time() - t0), flush=True)
    value = core2boot.host_handoff(host)
    print("[host] handoff=0x%08X" % (value or 0), flush=True)

    sc = SC2.SecondCore(host, entry=core2boot.ENTRY, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "fatal": False, "stop": False,
          "trace": [], "visit": collections.Counter(), "loop": None,
          "uart": [], "writes": [], "intr": [], "delivered_pc": None}

    def on_code(u, address, size, user):
        st["n"] += 1
        if address == core2boot.SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= 2:
                u.mem_write(core2boot.HANDOFF, value.to_bytes(4, "little"))
                st["delivered"] = True
        if st["fatal"]:
            if 0x020275A0 <= address <= 0x020275C4:
                try:
                    uc.mem_write(0x3008005D, b"\x04")
                except Exception:
                    pass
            st["visit"][address] += 1
            if len(st["trace"]) < 400:
                st["trace"].append(address)
            if st["loop"] is None and st["visit"][address] >= 60:
                st["loop"] = address
                st["stop"] = True
                u.emu_stop()

    def on_intr(u, intno, user):
        nonlocal_fault = st["fatal"]
        pc = u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
        cpsr = u.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
        if not nonlocal_fault and intno == 3:
            st["fatal"] = True
            st["fault"] = {"pc": pc, "cpsr": cpsr,
                           "sp": u.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF,
                           "lr": u.reg_read(UC_ARM_REG_LR) & 0xFFFFFFFF}
            e0 = int.from_bytes(bytes(uc.mem_read(TTBR, 4)), "little")
            uc.mem_write(TTBR, (e0 & ~0x10).to_bytes(4, "little"))
            st["patched"] = "0x%08X" % (e0 & ~0x10)
            # 按 ARM 语义投递到真实向量入口 0x0C（ldr pc,[pc,#0x18] -> 0x3764）
            u.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | 0x17 | 0xC0)
            try:
                u.reg_write(UC_ARM_REG_SPSR, cpsr)
            except Exception:
                pass
            u.reg_write(UC_ARM_REG_LR, (pc + 4) & 0xFFFFFFFF)
            # 补缺失硬件：USIO 通道 2 的 TX-ready 位（0x3008005D bit2）。没有它，
            # 固件打印函数会在 0x020275B4 永远轮询（m31g 实测只发出 1 个字符 'C'）。
            uc.mem_write(0x3008005D, b"\x04")
            u.reg_write(UC_ARM_REG_PC, 0x0000000C)
            st["delivered_pc"] = 0x0C
            return
        if st["fatal"]:
            st["intr"].append({"intno": intno, "pc": pc, "cpsr": cpsr})

    def on_write(u, access, address, size, val, user):
        if st["fatal"]:
            if len(st["writes"]) < 600:
                st["writes"].append([address, size, val & 0xFFFFFFFF])
            if UART_LO <= address < UART_HI:
                st["uart"].append([address, size, val & 0xFFFFFFFF])

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, core2boot.ENTRY)
    sc.pc = core2boot.ENTRY

    reason = "count"
    stalls = 0
    t1 = time.time()
    while st["n"] < 1_200_000 and not st["stop"] and (time.time() - t1) < 90:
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

    # 重建 UART 输出（低字节按字符）
    chars = "".join(chr(v & 0xFF) if 32 <= (v & 0xFF) < 127 else "." for a, s, v in st["uart"])
    print("\n==== 结果 ====", flush=True)
    print("fault=%r patch=%s delivered_pc=0x%X" % (st.get("fault"), st.get("patched"), st.get("delivered_pc") or 0), flush=True)
    print("post-fault 指令数=%d 停下=%s 循环点=%s" % (
        sum(st["visit"].values()), reason, ("0x%08X" % st["loop"]) if st["loop"] else None), flush=True)
    print("前 40 条：%r" % ([hex(a) for a in st["trace"][:40]],), flush=True)
    print("UART 区写 %d 次：%r" % (len(st["uart"]), st["uart"][:60]), flush=True)
    print("UART 还原文本：%r" % chars, flush=True)
    print("UART 写总数=%d" % len(st["writes"]), flush=True)
    print("final pc=0x%08X cpsr=0x%08X sp=0x%08X"
          % (uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
             uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF,
             uc.reg_read(UC_ARM_REG_SP) & 0xFFFFFFFF), flush=True)
    print("\n打印函数 0x0100F7F8 反汇编：", flush=True)
    for line in disasm(uc, 0x0100F7F8, 16):
        print("  " + line, flush=True)
    print("\n0x3764 处理器反汇编：", flush=True)
    for line in disasm(uc, 0x3764, 8):
        print("  " + line, flush=True)

    res = {"fault": st.get("fault"), "patched": st.get("patched"),
           "trace_first": st["trace"][:120], "loop": st["loop"],
           "uart": st["uart"][:120], "uart_text": chars,
           "intr": st["intr"][:10], "writes_sample": st["writes"][:80],
           "visit_top": st["visit"].most_common(20),
           "final_pc": uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
           "elapsed_s": round(time.time() - t0, 1)}
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n结果已写 %s（%.1fs）" % (OUT, time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())