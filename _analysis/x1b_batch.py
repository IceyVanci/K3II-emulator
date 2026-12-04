# -*- coding: utf-8 -*-
"""X-1b：同上，但修好 PC 读取，并把「8 -> 非8」的每一条都完整列出来。"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

class _NullJournal:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
OB = 0x40A01808
RESET = 0x02000200

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.journal = _NullJournal()
cpu.timer_enable = True

tcb = []
obj = []
def on_w(u, access, address, size, value, user):
    pc = u.reg_read(UC_ARM_REG_PC)
    if TB <= address < TB + NSLOT * ST:
        slot, rem = divmod(address - TB, ST)
        if rem == 0x3B:
            old = int.from_bytes(bytes(u.mem_read(address, 1)), "little")
            tcb.append((cpu.ins, cpu.timer_ticks, pc, slot, old, value & 0xFF))
        return
    if OB <= address < OB + 0x2800:
        try: old = int.from_bytes(bytes(u.mem_read(address, 4)), "little")
        except Exception: old = -1
        obj.append((cpu.ins, cpu.timer_ticks, pc, address, value & 0xFFFFFFFF, old))

cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=TB, end=max(TB + NSLOT * ST, OB + 0x2800))
t0 = time.time()
cpu._stop_reason = ""
cpu.run(entry=RESET, max_ins=1_150_000_000)
print("停止 ins=%d ticks=%d reason=%s 用时 %.0fs" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason, time.time()-t0))

def r8(a):  return int.from_bytes(bytes(cpu.mu.mem_read(a, 1)), "little")
dist = collections.Counter(r8(TB + s*ST + 0x3B) for s in range(NSLOT))
print("最终分布 %s" % dict(sorted(dist.items())))

print()
print("== TCB 状态写 %d 条；其中 旧值/新值 涉及 0x08 的 %d 条 ==" %
      (len(tcb), sum(1 for w in tcb if w[4] == 8 or w[5] == 8)))
for ins, tick, pc, slot, old, new in tcb:
    if old == 8 or new == 8:
        print("   ins=%-11d tick=%-6d pc=0x%08X 槽%2d 0x%02X -> 0x%02X" % (ins, tick, pc, slot, old, new))

print()
print("== 内核对象区写 %d 条 ==" % len(obj))
bypc = collections.Counter(w[2] for w in obj)
for pc, n in bypc.most_common(30):
    print("   pc=0x%08X %d 次" % (pc, n))
print()
print("== 对象区写：按对象地址聚类（前 40）==")
byaddr = collections.Counter(w[3] for w in obj)
for a, n in byaddr.most_common(40):
    print("   0x%08X %d 次" % (a, n))
print()
print("== 对象区写：最后 60 条 ==")
for ins, tick, pc, a, val, old in obj[-60:]:
    print("   ins=%-11d tick=%-6d pc=0x%08X 0x%08X = 0x%08X (旧 0x%08X)" % (ins, tick, pc, a, val, old))
