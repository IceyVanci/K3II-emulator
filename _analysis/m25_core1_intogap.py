# -*- coding: utf-8 -*-
"""M26 判性实验：第二核到底是"怎么"把 PC 送进 0x00100000-0x001027FF 的。

判性目标（一次到位，不猜）：
  1) 首次进入该区间的 PC 是多少、前一条指令是什么、属于哪种控制转移；
  2) 停下那一刻 16 个寄存器里哪个等于目标地址（=> 寄存器分支 / 栈取回 / 立即数）；
  3) CPSR 模式有没有变（=> 是不是异常入口）；
  4) 进入之后是怎么"滑"的（是否执行到 0 字节 => andeq 空转）；
  5) 该区起始处与 0x00102800 处各是什么内容（零 / 数据）。
"""
import collections, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin")
BASE, LEN = 0x02000000, None
RESET, HANDOFF, SPIN_LD = 0x02000200, 0xC0001FFC, 0x02000424
GAP_LO, GAP_HI = 0x00100000, 0x00102800
img = open(IMG, "rb").read()
LEN = len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dis_static(addr):
    if not (BASE <= addr < BASE + LEN):
        return None
    return next(md.disasm(img[addr - BASE: addr - BASE + 4], addr), None)

def raw(mu, addr, n=4):
    try:
        return bytes(mu.mem_read(addr, n))
    except Exception:
        return None

def dis_dyn(mu, addr):
    b = raw(mu, addr, 4)
    if not b:
        return "（读不出）"
    i = next(md.disasm(b, addr), None)
    return ("%s %s" % (i.mnemonic, i.op_str)) if i else ("?? %s" % b.hex())

def main():
    host = Cpu(img); host.timer_enable = False
    got = {"v": None}
    def on_w(u, a, address, size, value, user):
        if address <= HANDOFF < address + size and value:
            got["v"] = value & 0xFFFFFFFF
    hh = host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    host.run(entry=RESET, max_ins=700_000)
    host.mu.hook_del(hh)
    print("A9 交班字：%r" % (got["v"],))
    if not got["v"]:
        print("拿不到交班字，退出"); return

    sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
    uc = sc.uc
    ring = collections.deque(maxlen=40)
    st = {"n": 0, "spin": 0, "del": False, "stop": False, "entry_pc": None,
          "inrange": collections.Counter(), "tail": collections.deque(maxlen=40)}

    def on_code(u, address, size, user):
        st["n"] += 1
        if address == SPIN_LD:
            st["spin"] += 1
            if not st["del"] and st["spin"] >= 2:
                u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
        if st["stop"]:
            return
        ring.append(address)
        if GAP_LO <= address < GAP_HI:
            st["stop"] = True
            st["entry_pc"] = address
            u.emu_stop()
    uc.hook_add(UC_HOOK_CODE, on_code)

    sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
    r = None
    while st["n"] < 1_300_000 and not st["stop"]:
        r = sc.run(max_ins=100_000, timeout_s=90.0)
        if r["reason"] != "count" or r["guard"]:
            break
    print("跑 %d 条后首次进入 [0x%08X,0x%08X)：pc=0x%08X（stop=%s，reason=%r，guard=%r）"
          % (st["n"], GAP_LO, GAP_HI, st["entry_pc"] or 0, st["stop"],
             (r or {}).get("reason"), (r or {}).get("guard")))
    if not st["stop"]:
        print("整个预算内没有进入该区间。最后 12 条 PC：")
        for a in list(ring)[-12:]:
            print("   0x%08X  %s" % (a, dis_dyn(uc, a)))
        return

    # ---- 停下时的现场（这条 in-range 指令尚未执行，寄存器仍是分支后的值）----
    regs = {}
    for name in ("R0","R1","R2","R3","R4","R5","R6","R7","R8","R9","R10","R11","R12","SP","LR"):
        regs[name] = getattr(UC_ARM_REG_ + name, "value", None) if False else globals()["UC_ARM_REG_" + name]
    vals = {k: uc.reg_read(v) & 0xFFFFFFFF for k, v in regs.items()}
    cpsr = uc.reg_read(UC_ARM_REG_CPSR) & 0xFFFFFFFF
    vals["PC"] = st["entry_pc"]
    print("\n=== 停下现场 ===")
    print("  " + "  ".join("%s=0x%08X" % (k, vals[k]) for k in ("R0","R1","R2","R3","R4","R5")))
    print("  " + "  ".join("%s=0x%08X" % (k, vals[k]) for k in ("R6","R7","R8","R9","R10","R11")))
    print("  " + "  ".join("%s=0x%08X" % (k, vals[k]) for k in ("R12","SP","LR","PC")))
    print("  CPSR=0x%08X mode=0x%02X I=%d F=%d T=%d"
          % (cpsr, cpsr & 0x1F, (cpsr >> 7) & 1, (cpsr >> 6) & 1, (cpsr >> 5) & 1))
    hit = [k for k, v in vals.items() if v == st["entry_pc"]]
    print("  值等于目标地址的寄存器：%r" % (hit,))

    # ---- 前 12 条（含前一条控制转移）----
    prev = list(ring)[:-1]
    print("\n=== 进入前的 PC 轨迹（旧→新，最后一条=分支指令）===")
    for a in prev[-8:]:
        print("   0x%08X  %s" % (a, dis_dyn(uc, a)))
    if prev:
        b = prev[-1]
        print("\n=== 分支指令（0x%08X，静态反汇编）===" % b)
        ins = dis_static(b)
        print("   %s" % (("%s %s" % (ins.mnemonic, ins.op_str)) if ins else "（不在镜像里，动态读）" + dis_dyn(uc, b)))

    # ---- 进入之后怎么滑 ----
    print("\n=== 进入之后的滑动（再跑 40 条，记录 in-range PC）===")
    st["stop"] = True  # 让记录钩子不再停
    slide = []
    def on_code2(u, address, size, user):
        if len(slide) < 24:
            slide.append((address, raw(u, address, 4)))
    h2 = uc.hook_add(UC_HOOK_CODE, on_code2)
    n0 = st["n"]
    try:
        sc.run(max_ins=40, timeout_s=20.0)
    except Exception as exc:
        print("   跑飞：%r" % (exc,))
    uc.hook_del(h2)
    for a, b4 in slide:
        print("   0x%08X  bytes=%s  %s" % (a, (b4 or b"").hex() or "??", dis_dyn(uc, a)))

    # ---- 区域内容 ----
    print("\n=== 区域内内容抽样 ===")
    for a, n in ((0x00100000, 16), (0x001027C0, 64), (0x001027F0, 32), (0x00102800, 32)):
        b = raw(uc, a, n)
        print("   0x%08X  %s" % (a, ("（读不出）" if b is None else b.hex())))
    print("\nSVC 计数=%r  skip=%d  未知异常=%r"
          % (dict(sc.svc), sc.skips, getattr(sc, "unknown_intr", None)))
    ff = getattr(sc, "first_fault", None)
    print("first_fault=%r" % (ff,))

main()
