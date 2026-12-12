# -*- coding: utf-8 -*-
"""M24-b（修正版）：第二核跑起来之后**会不会去登记服务**？

上一版踩了一个坑：`SecondCore.run()` 在出错时也会把 `ins += max_ins`（它假设跑满），
所以"跑 5,000,000 条、0.2 s、末 pc=0x3C"其实是**早就 uc-error 了**。
本版按子代理的成功配方：分块跑 + 每块看 reason + 用全指令钩子自己数真实条数。
"""
import os, sys, time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_CPSR

from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMAGE = os.path.join(HERE, "p0_image.bin")
RESET = 0x02000200
HANDOFF = 0xC0001FFC
SPIN_LD = 0x02000424
REG_API = 0x02135628
STUB_FILL = 0x0213534C
TABLE_LO, TABLE_HI = 0x40A08E00, 0x40A0C000
MILESTONES = {0x02020100: "第二核主体", 0x020214FC: "拷贝后继续", 0x02135628: "注册 API",
              0x0213534C: "桩填充", 0x022EC3BC: "A9 交班写点(不该由第二核执行)"}
BUDGET = 3_000_000


def u32(uc, addr):
    try:
        return int.from_bytes(bytes(uc.mem_read(addr, 4)), "little")
    except Exception:
        return None


def main():
    image = open(IMAGE, "rb").read()
    host = Cpu(image)
    host.timer_enable = False
    got = {"value": None}
    def on_w(u, access, address, size, value, user):
        if address <= HANDOFF < address + size and value:
            got["value"] = value & 0xFFFFFFFF
    host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    host.run(entry=RESET, max_ins=700_000)
    print("宿主 A9：交班字 = 0x%08X" % got["value"])

    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    st = {"n": 0, "spin": 0, "delivered": False, "api": [], "table_w": [], "stub": 0,
          "ms": {}, "pages": {}, "hot": {}, "prev": None}

    def on_code(u, address, size, user):
        st["n"] += 1
        st["hot"][address] = st["hot"].get(address, 0) + 1
        pg = address >> 12
        st["pages"][pg] = st["pages"].get(pg, 0) + 1
        st["prev"] = address
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["delivered"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["value"].to_bytes(4, "little"))
                st["delivered"] = True
        if address in MILESTONES and address not in st["ms"]:
            st["ms"][address] = {"ins": st["n"], "hits": 0, "name": MILESTONES[address]}
        if address in st["ms"]:
            st["ms"][address]["hits"] += 1

    def on_api(u, address, size, user):
        st["api"].append((st["n"], u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF,
                          u.reg_read(UC_ARM_REG_R1) & 0xFFFFFFFF, st["prev"]))

    def on_stub(u, address, size, user):
        st["stub"] += 1

    def on_tw(u, access, address, size, value, user):
        st["table_w"].append((st["n"], address, value & 0xFFFFFFFF,
                              u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_CODE, on_api, begin=REG_API, end=REG_API)
    uc.hook_add(UC_HOOK_CODE, on_stub, begin=STUB_FILL, end=STUB_FILL)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_tw, begin=TABLE_LO, end=TABLE_HI - 1)

    sc.reset()
    uc.reg_write(UC_ARM_REG_PC, RESET)
    sc.pc = RESET

    t0 = time.perf_counter()
    chunks = 0
    while st["n"] < BUDGET:
        r = sc.run(max_ins=100_000, timeout_s=60.0)
        chunks += 1
        if r["reason"] != "count":
            print("  中断于第 %d 块：reason=%r pc=0x%08X" % (chunks, r["reason"], r["pc"]))
            break
        if r["guard"]:
            print("  pc-guard：%r" % (r["guard"],))
            break
    dt = time.perf_counter() - t0
    pc = uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF
    cpsr = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
    print("\n真实执行 %d 条，%.1f s，末 pc=0x%08X，CPSR=0x%08X，SVC=%r，跳过 %d"
          % (st["n"], dt, pc, cpsr, dict(sc.svc), sc.skips))
    print("自旋圈数 %d（投递=%s）；触及页数 %d" % (st["spin"], st["delivered"], len(st["pages"])))
    print("里程碑：")
    for a, m in sorted(st["ms"].items(), key=lambda kv: kv[1]["ins"]):
        print("  0x%08X  ins=%-9d hits=%-5d %s" % (a, m["ins"], m["hits"], m["name"]))
    print("\n注册 API 被进入 %d 次" % len(st["api"]))
    for ins, r0, r1, prev in st["api"][:20]:
        print("   ins=%-9d index=%-5d desc=0x%08X (来自 0x%08X)" % (ins, r0, r1, prev or 0))
    print("桩填充命中 %d 次；服务表写 %d 次" % (st["stub"], len(st["table_w"])))
    if st["table_w"]:
        addrs = sorted({a for _, a, _, _ in st["table_w"]})
        print("   涉及地址 %d 个：%s" % (len(addrs), ["0x%08X" % a for a in addrs[:20]]))
    print("\n== 判定 ==")
    if st["api"] or st["table_w"]:
        print("  第二核**会**碰服务登记 —— P1 的登记者很可能就是它")
    else:
        print("  在这 %d 条里，第二核既没调注册 API、也没写服务表" % st["n"])
    hot = sorted(st["hot"].items(), key=lambda kv: -kv[1])[:8]
    print("  最热 PC：" + ", ".join("0x%08X×%d" % (a, n) for a, n in hot))


main()
