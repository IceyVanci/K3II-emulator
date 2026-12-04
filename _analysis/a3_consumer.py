
# -*- coding: utf-8 -*-
"""A-3：IRQ 0xB0 打开的两个内核事件位（句柄 117 / 128）由谁消费？"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin")
SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TCB_TABLE, TCB_STRIDE = 0x409F8008, 0xF0
OBJ_TABLE, OBJ_STRIDE = 0x40A01808, 0x20

def h2a(h): return OBJ_TABLE + (h-1)*OBJ_STRIDE
def a2h(a): return (a - OBJ_TABLE)//OBJ_STRIDE + 1

cpu, _ = S.restore(open(IMG, "rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")

print("=== 句柄 117 / 128 的对象头部 ===")
for h in (117, 128):
    a = h2a(h)
    ws = " ".join("%08X" % r32(a+4*k) for k in range(8))
    print("  句柄 %3d @0x%08X: %s" % (h, a, ws))
print()

print("=== 全部 TCB 的等待对象，标出等 117/128 的 ===")
targets = {h2a(117), h2a(128)}
found = []
for s in range(96):
    t = TCB_TABLE + s*TCB_STRIDE
    try:
        st = r8(t + 0x3B); wobj = r32(t + 0x4C)
    except Exception:
        break
    if wobj in targets:
        found.append((s, st, wobj, a2h(wobj)))
        print("  槽 %2d 状态=%d 等待对象=0x%08X (句柄 %d)" % (s, st, wobj, a2h(wobj)))
if not found:
    print("  （当前没有任务等在这两个对象上）")
print()

print("=== 谁在等这两个句柄：全槽快照（状态/等待对象/入口） ===")
for s in range(96):
    t = TCB_TABLE + s*TCB_STRIDE
    try:
        st = r8(t + 0x3B); wobj = r32(t + 0x4C); arg = r32(t + 0x0C)
    except Exception:
        break
    if st == 2 and wobj:
        print("  槽 %2d 状态=2 等待句柄 %3d 入口arg=0x%08X" % (s, a2h(wobj), arg))
print()

print("=== 注入 0xB0 后再跑 50 万条，任务/对象有无变化 ===")
def state():
    t, o = {}, {}
    for s in range(96):
        try: t[s] = r8(TCB_TABLE + s*TCB_STRIDE + 0x3B)
        except Exception: break
    for h in range(1, 211):
        try: o[h] = r32(h2a(h) + 0x1C)
        except Exception: break
    return t, o
t0, o0 = state()
cpu.irq_period = 0; cpu.timer_enable = False
cpu._pending_irq = None; cpu._irq_due = False
pc0 = uc.reg_read(0x0) if False else uc.reg_read(15)
for i in range(3):
    cpu.irqs_raised += 1
    cpu._ic_pending(0xB0)
    r = cpu.run(entry=uc.reg_read(15), max_ins=cpu.ins + 200_000)
    print("  第 %d 次注入后 stop=%s ins=%d 取走总数=%d" % (i+1, r.get("stop_reason"), cpu.ins, cpu.irqs_taken))
t1, o1 = state()
dt = {k:(t0.get(k),v) for k,v in t1.items() if t0.get(k)!=v}
do = {k:(o0.get(k),v) for k,v in o1.items() if o0.get(k)!=v}
print("  任务状态变化 %d 项: %s" % (len(dt), dt))
print("  对象位图变化 %d 项: %s" % (len(do), {k:("0x%08X->0x%08X"%v) for k,v in list(do.items())[:12]}))
