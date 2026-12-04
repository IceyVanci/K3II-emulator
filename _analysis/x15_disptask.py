# -*- coding: utf-8 -*-
"""X-15：把显示相关三个任务（槽65/66/67）第一次被派发时执行的代码原样抓下来。
做法：跑到它们启动前 200 万条，然后开代码钩子，只记录 SP 落在这三个任务栈里的 PC。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
RANGES = {65: (0x7EA80000, 0x7EA85000), 66: (0x7EA82000, 0x7EA87000), 67: (0x7EA84000, 0x7EA89000)}
# 用各任务自己的 SP 起点区分：槽65 sp=0x7EA82D7C 槽66 0x7EA8457C 槽67 0x7EA85D7C
OWNER = [(0x7EA82000, 0x7EA84000, 65), (0x7EA84000, 0x7EA85800, 66), (0x7EA85800, 0x7EA87800, 67)]

class _NJ:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass

cp = Cpu(data, mode="strict", with_devices=True)
cp.journal = _NJ(); cp.timer_enable = True
W0, W1 = 1_124_360_000, 1_124_390_000
cp._stop_reason = ""
cp.run(entry=0x02000200, max_ins=W0)
print("窗口前 ins=%d ticks=%d" % (cp.ins, cp.timer_ticks))
trace = collections.defaultdict(list)
def on_c(u, address, size, user):
    sp = u.reg_read(UC_ARM_REG_SP)
    for lo, hi, slot in OWNER:
        if lo <= sp < hi:
            trace[slot].append((cp.ins, address, sp, u.reg_read(UC_ARM_REG_LR)))
            return
h = cp.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x03000000)
cp._stop_reason = ""
cp.run(entry=cp.mu.reg_read(UC_ARM_REG_PC), max_ins=W1)
cp.mu.hook_del(h)
print("窗口后 ins=%d ticks=%d" % (cp.ins, cp.timer_ticks))
for slot in (65, 66, 67):
    seq = trace.get(slot, [])
    print()
    print("== 槽%d 在窗口内的执行轨迹（%d 条）==" % (slot, len(seq)))
    # 只打印控制流不连续的点
    prev = None
    shown = 0
    for ins, pc, sp, lr in seq:
        if prev is not None and pc == prev + 4:
            prev = pc; continue
        prev = pc
        print("   ins=%-12d pc=0x%08X sp=0x%08X lr=0x%08X" % (ins, pc, sp, lr))
        shown += 1
        if shown >= 90:
            print("   ...（省略）"); break
