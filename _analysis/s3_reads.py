# -*- coding: utf-8 -*-
"""S-3：稳态里在读哪些硬件寄存器？—— 谁在等一个永远不为真的状态。

从检查点跑 200 万条，统计所有**外设区**的读地址，按区域和具体地址排序。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
cpu.timer_enable = True
byaddr = collections.Counter()
bypage = collections.Counter()
values = collections.defaultdict(collections.Counter)
def on_r(u, access, address, size, value, user):
    if 0x02000000 <= address < 0x03000000: return
    if 0x40000000 <= address < 0xBFFFFFFF: return
    byaddr[address] += 1
    bypage[(address >> 12) << 12] += 1
    try:
        v = int.from_bytes(bytes(u.mem_read(address, 4)), "little")
    except Exception:
        v = -1
    values[address][v] += 1
h = mu.hook_add(UC_HOOK_MEM_READ, on_r)
t0 = cpu.ins
cpu._stop_reason = ""
cpu.run(entry=mu.reg_read(15) if False else 0, max_ins=0) if False else None
from unicorn.arm_const import UC_ARM_REG_PC as PC
cpu._stop_reason = ""
cpu.run(entry=mu.reg_read(PC), max_ins=t0 + 2_000_000)
mu.hook_del(h)
print("跑 %d 条（ticks -> %d）stop=%s" % (cpu.ins - t0, cpu.timer_ticks, cpu._stop_reason))
print()
print("== 外设读：按页 ==")
for p, n in bypage.most_common(20):
    print("   页 0x%08X  %d 次" % (p, n))
print()
print("== 外设读：具体地址 Top 25（含读到的值分布）==")
for a, n in byaddr.most_common(25):
    vs = values[a]
    dist = ", ".join("0x%08X×%d" % (v, c) for v, c in vs.most_common(3))
    print("   0x%08X  %6d 次   读到: %s" % (a, n, dist))
