
# -*- coding: utf-8 -*-
"""B-2：双核上下文切换跑 C-Core（带 PC 护栏，小步推进）。"""
import sys, os, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.dualcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
uc = cpu.mu
u32 = lambda a: (lambda: int.from_bytes(bytes(uc.mem_read(a,4)),"little"))() if True else None
def rd(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("A9 恢复: ins=%d  0xC0001FFC=0x%08X" % (cpu.ins, rd(0xC0001FFC) or 0))
print("交叉核对子代理 s-irq：[0x404A7A8C]=0x4030832C 向量表, 中断记录表 [0x40308118]=0x%08X, 项数 [0x40308114]=0x%X"
      % (rd(0x40308118) or 0, rd(0x40308114) or 0))
print()

core = SecondCore(cpu, entry=0x02020100, sp=0xC0008000, cpsr=0x13 | 0xC0)
WATCH = {"n": 0, "first": None}
def on_write(u, access, address, size, value, user):
    if 0x40006944 <= address < 0x40007830:
        WATCH["n"] += 1
        if WATCH["first"] is None:
            WATCH["first"] = (u.reg_read(UC_ARM_REG_PC), address, value)
uc.hook_add(UC_HOOK_MEM_WRITE, on_write, 1, 0, 0x40006944, 0x40007830)

def entries():
    out = []
    for i in range(0x13D):
        a = 0x40006944 + i*12
        w2 = rd(a+8)
        if w2:
            out.append((i, w2))
    return out

TOTAL = 0
t0 = time.time()
for rnd in range(40):
    r = core.run(50_000)
    TOTAL += 50_000
    ents = entries()
    print("轮 %2d pc=0x%08X %-8s guard=%s 登记写=%d 项=%d SVC=%d %s"
          % (rnd, r["pc"], r["reason"],
             ("0x%08X" % r["guard_at"]) if r["guard_at"] else "-",
             WATCH["n"], len(ents), sum(r["svc"].values()),
             ("ERR:" + (r["error"] or "")[:36]) if r["error"] else ""))
    if r["reason"] != "count":
        break
    if ents:
        print("   登记表有内容，收")
        break
    if time.time() - t0 > 420:
        print("   时间到，收")
        break

print()
print("累计 ~%d 条 ; 切换 %d 次 ; 用时 %.0fs" % (TOTAL, core.switch_count, time.time()-t0))
print("首次写登记区: %r" % (WATCH["first"],))
print("SVC: %s" % (", ".join("0x%X x%d" % kv for kv in sorted(core.svc.items())) or "无"))
print("跳过未实现指令: %s" % (", ".join("%08X x%d" % kv for kv in sorted(core.skips.items(), key=lambda kv:-kv[1])[:6]) or "无"))
print()
print("SRAM 0x01002400 前 16 字节: %s" % bytes(uc.mem_read(0x01002400, 16)).hex(" "))
print("SRAM 0x00102800 前 16 字节: %s" % bytes(uc.mem_read(0x00102800, 16)).hex(" "))
print()
ents = entries()
print("=== 资源登记表：共 %d 项 ===" % len(ents))
for rid, obj in ents[:40]:
    p10, m24, idb = rd(obj+0x10), rd(obj+0x24), rd(obj+4)
    lvl = rd(p10) if p10 is not None else None
    print("  id 0x%03X obj=%08X 自报id=0x%X +0x10=%s +0x24=%s [addr]=%s"
          % (rid, obj, idb or 0, ("0x%08X"%p10) if p10 is not None else "--",
             ("0x%08X"%m24) if m24 is not None else "--",
             ("0x%08X"%lvl) if lvl is not None else "不可读"))
core.close()
