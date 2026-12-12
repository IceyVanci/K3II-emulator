# -*- coding: utf-8 -*-
"""M24-c：给 0x00380000-0x00400000 补一块**零初始化 RAM**（假设），看第二核能走多远。

依据（诚实标注）：镜像里有 **371 个 4 对齐字面量**指向 0x00380000-0x00400000（表在 0x2e0/0x2a2 数据区），
所以这块地址**确实存在**；但它的内容该是什么，我们没有直接证据 ⇒ 本实验把它按"零初始化 RAM"假设补上，
并明确标注：**这是假设，不是实测**。目的：看第二核是"继续往前走"还是"其实依赖 A9 先初始化那些结构"。
"""
import os, sys, time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_CPSR

from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMAGE = os.path.join(HERE, "p0_image.bin")
RESET = 0x02000200
HANDOFF = 0xC0001FFC
SPIN_LD = 0x02000424
REG_API = 0x02135628
NEW_LO, NEW_SZ = 0x00300000, 0x00100000
BUDGET = 2_000_000


def main():
    image = open(IMAGE, "rb").read()
    host = Cpu(image); host.timer_enable = False
    got = {"v": None}
    def on_w(u, access, address, size, value, user):
        if address <= HANDOFF < address + size and value:
            got["v"] = value & 0xFFFFFFFF
    host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    host.run(entry=RESET, max_ins=700_000)
    print("A9 交班字 = 0x%08X" % got["v"])

    # 假设：0x00300000-0x00400000 是一块 RAM（镜像里有 371 个指针指进来）
    SC2.CODE_RANGES = tuple(SC2.CODE_RANGES) + ((NEW_LO, NEW_LO + NEW_SZ),)

    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    try:
        uc.mem_map(NEW_LO, NEW_SZ)
        print("已映射 0x%08X-0x%08X（零页，**假设**）" % (NEW_LO, NEW_LO + NEW_SZ))
    except Exception as exc:
        print("映射失败（可能已映射）：%r" % (exc,))

    st = {"n": 0, "spin": 0, "del": False, "api": [], "tw": 0, "ms": {}, "hot": {},
          "unmapped": []}
    def on_code(u, address, size, user):
        st["n"] += 1
        st["hot"][address] = st["hot"].get(address, 0) + 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if address in (0x02020100, 0x020214FC, REG_API) and address not in st["ms"]:
            st["ms"][address] = st["n"]
    def on_api(u, a, s, user):
        st["api"].append((st["n"], u.reg_read(UC_ARM_REG_R0) & 0xFFFFFFFF))
    def on_tw(u, access, address, size, value, user):
        st["tw"] += 1
    def on_unmapped(u, access, address, size, value, user):
        if len(st["unmapped"]) < 8:
            st["unmapped"].append((access, address, u.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF))
        return False

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_CODE, on_api, begin=REG_API, end=REG_API)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_tw, begin=0x40A08E00, end=0x40A0BFFF)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)

    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    t0 = time.perf_counter()
    while st["n"] < BUDGET:
        r = sc.run(max_ins=100_000, timeout_s=60.0)
        if r["reason"] != "count":
            print("停止：reason=%r pc=0x%08X（第 %d 条）" % (r["reason"], r["pc"], st["n"]))
            break
        if r["guard"]:
            print("pc-guard @ 0x%08X（第 %d 条）" % (r["guard"], st["n"])); break
    print("\n真实执行 %d 条，%.1f s，末 pc=0x%08X，CPSR=0x%08X，跳过 %d"
          % (st["n"], time.perf_counter() - t0, uc.reg_read(UC_ARM_REG_PC) & 0xFFFFFFFF,
             uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF, sc.skips))
    print("里程碑：" + ", ".join("0x%08X@%d" % (a, n) for a, n in sorted(st["ms"].items(), key=lambda kv: kv[1])))
    print("注册 API：%d 次；服务表写：%d 次" % (len(st["api"]), st["tw"]))
    if st["unmapped"]:
        print("未映射访问（前 8）：%r" % (st["unmapped"],))
    hot = sorted(st["hot"].items(), key=lambda kv: -kv[1])[:8]
    print("最热 PC：" + ", ".join("0x%08X×%d" % (a, n) for a, n in hot))


main()
