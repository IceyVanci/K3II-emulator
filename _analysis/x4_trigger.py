# -*- coding: utf-8 -*-
"""X-4：抓住 tick 11238 那一下「84 个任务同时 dormant->running」的触发点。

做法：
  1) 先跑到 ins=1,123,935,000（批量启动前半步）
  2) 打开代码钩子，记录控制流跳转（pc 不连续的点，带 sp/lr）
  3) 跑到 ins=1,123,945,000
  4) 同时把全部 TCB 状态写记录留下，事后打印所有「非 0x00->0x08」的迁移
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu

class _NullJournal:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
RESET = 0x02000200
BURST = 1_123_940_989
W0, W1 = BURST - 6_000, BURST + 6_000

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.journal = _NullJournal()
cpu.timer_enable = True

tcb = []
def on_w(u, access, address, size, value, user):
    if TB <= address < TB + NSLOT * ST:
        slot, rem = divmod(address - TB, ST)
        if rem == 0x3B:
            old = int.from_bytes(bytes(u.mem_read(address, 1)), "little")
            tcb.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), slot, old, value & 0xFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=TB, end=TB + NSLOT * ST)

t0 = time.time()
cpu._stop_reason = ""
cpu.run(entry=RESET, max_ins=W0)
print("到达窗口前：ins=%d ticks=%d reason=%s (%.0fs)" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason, time.time()-t0))

trace = []
last = [-4]
def on_c(u, address, size, user):
    if last[0] != -4 and address == last[0] + 4:
        last[0] = address
        return
    trace.append((cpu.ins, cpu.timer_ticks, address,
                  u.reg_read(UC_ARM_REG_SP), u.reg_read(UC_ARM_REG_LR)))
    last[0] = address
h = cpu.mu.hook_add(UC_HOOK_CODE, on_c)
cpu._stop_reason = ""
cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=W1)
cpu.mu.hook_del(h)
print("窗口结束：ins=%d ticks=%d reason=%s 记录跳转 %d 条" % (cpu.ins, cpu.timer_ticks, cpu._stop_reason, len(trace)))

def r8(a):  return int.from_bytes(bytes(cpu.mu.mem_read(a, 1)), "little")
def r32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a, 4)), "little")
    except Exception: return -1

print()
print("== 窗口内控制流（ins, tick, pc, sp, lr）==")
for ins, tick, pc, sp, lr in trace[:400]:
    print("   %-12d t=%-6d pc=0x%08X sp=0x%08X lr=0x%08X" % (ins, tick, pc, sp, lr))
if len(trace) > 400:
    print("   ...共 %d 条" % len(trace))

print()
print("== 非 0x00->0x08 的状态迁移 ==")
for ins, tick, pc, slot, old, new in tcb:
    if not (old == 0 and new == 8):
        print("   ins=%-12d t=%-6d pc=0x%08X 槽%2d 0x%02X -> 0x%02X" % (ins, tick, pc, slot, old, new))

print()
print("== 尾声 96 槽 ==")
for s in range(NSLOT):
    t = TB + s*ST
    st = r8(t + 0x3B)
    if st == 0: continue
    print("   槽%2d st=0x%02X arg=0x%08X wait=0x%08X mask=0x%08X pc_off=0x%08X"
          % (s, st, r32(t+0x0C), r32(t+0x4C), r32(t+0x80), r32(t+0xDC)))
