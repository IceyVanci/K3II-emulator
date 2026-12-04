# -*- coding: utf-8 -*-
"""X-1：定位「批量启动」的确切时刻，并记录是谁把 87 个 dormant 任务改成可运行。

做法：对 TCB 表（0x409F8008, 步长 0xF0, 96 槽）的状态字节 +0x3B 和内核对象表
（0x40A01808, 步长 0x20）做写监视，记录 (ins, tick, pc, 旧值, 新值)。
轮廓：复位 + timer_enable=True + timer_irq=29，跑到 ins=1.15e9。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine.cpu import Cpu

class _NullJournal:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
OB, OS = 0x40A01808, 0x20
RESET = 0x02000200

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.journal = _NullJournal()
cpu.timer_enable = True

tcb_writes = []      # (ins, tick, pc, slot, old, new)
obj_writes = []      # (ins, tick, pc, obj, off, old, new)
MAXLOG = 4000

def on_w(u, access, address, size, value, user):
    pc = u.reg_read(15)
    ins, tick = cpu.ins, cpu.timer_ticks
    if TB <= address < TB + NSLOT * ST:
        off = address - TB
        slot, rem = divmod(off, ST)
        if rem == 0x3B:
            old = int.from_bytes(bytes(u.mem_read(address, 1)), "little")
            if len(tcb_writes) < MAXLOG:
                tcb_writes.append((ins, tick, pc, slot, old, value & 0xFF))
        return
    if OB <= address < OB + 0x2000:
        if len(obj_writes) < MAXLOG:
            try:
                old = int.from_bytes(bytes(u.mem_read(address, 4)), "little")
            except Exception:
                old = -1
            obj_writes.append((ins, tick, pc, address - OB, value & 0xFFFFFFFF, old))

cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=min(TB, OB), end=max(TB + NSLOT * ST, OB + 0x2000))

t0 = time.time()
cpu._stop_reason = ""
cpu.run(entry=RESET, max_ins=1_150_000_000)

def r8(a):  return int.from_bytes(bytes(cpu.mu.mem_read(a, 1)), "little")
def r32(a): return int.from_bytes(bytes(cpu.mu.mem_read(a, 4)), "little")

print("停止：ins=%d ticks=%d reason=%s 用时 %.0fs" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason, time.time() - t0))
dist = collections.Counter(r8(TB + s * ST + 0x3B) for s in range(NSLOT))
print("最终状态分布 %s" % dict(sorted(dist.items())))

print()
print("== TCB 状态字节写记录 %d 条 ==" % len(tcb_writes))
for ins, tick, pc, slot, old, new in tcb_writes[:120]:
    print("   ins=%-11d tick=%-6d pc=0x%08X 槽%2d  0x%02X -> 0x%02X" % (ins, tick, pc, slot, old, new))
if len(tcb_writes) > 120:
    print("   ...共 %d 条" % len(tcb_writes))

print()
print("== 内核对象区写记录 %d 条 ==" % len(obj_writes))
bypc = collections.Counter(w[2] for w in obj_writes)
for pc, n in bypc.most_common(25):
    print("   pc=0x%08X %d 次" % (pc, n))
print()
for w in obj_writes[:80]:
    ins, tick, pc, off, val, old = w
    print("   ins=%-11d tick=%-6d pc=0x%08X obj+0x%04X = 0x%08X (旧 0x%08X)" % (ins, tick, pc, off, val, old))

print()
print("== 最终 96 槽明细 ==")
for s in range(NSLOT):
    t = TB + s * ST
    try:
        st = r8(t + 0x3B)
    except Exception:
        break
    if st == 0:
        continue
    print("   槽%2d 状态=0x%02X arg=0x%08X 等待对象=0x%08X 掩码=0x%08X 返回槽=0x%08X pc%=0x%08X"
          % (s, st, r32(t + 0x0C), r32(t + 0x4C), r32(t + 0x80), r32(t + 0x50), r32(t + 0xDC)))
