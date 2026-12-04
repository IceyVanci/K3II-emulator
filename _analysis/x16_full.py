# -*- coding: utf-8 -*-
"""X-16：把这三次派发的**完整指令流**抓下来（不做过滤），看清它们在第几步阻塞。"""
import sys, os, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
STARTS = {65: 1_124_366_768, 66: 1_124_367_699, 67: 1_124_368_617}
class _NJ:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass
cp = Cpu(data, mode="strict", with_devices=True)
cp.journal = _NJ(); cp.timer_enable = True
W0, W1 = 1_124_366_700, 1_124_372_000
cp._stop_reason = ""
cp.run(entry=0x02000200, max_ins=W0)
print("窗口前 ins=%d ticks=%d" % (cp.ins, cp.timer_ticks))
rec = []
def on_c(u, address, size, user):
    rec.append((cp.ins, address, u.reg_read(UC_ARM_REG_SP), u.reg_read(UC_ARM_REG_LR)))
h = cp.mu.hook_add(UC_HOOK_CODE, on_c, begin=0x02000000, end=0x03000000)
cp._stop_reason = ""
cp.run(entry=cp.mu.reg_read(15) if False else 0, max_ins=W1) if False else None
from unicorn.arm_const import UC_ARM_REG_PC
cp._stop_reason = ""
cp.run(entry=cp.mu.reg_read(UC_ARM_REG_PC), max_ins=W1)
cp.mu.hook_del(h)
print("窗口后 ins=%d ticks=%d 记录 %d 条" % (cp.ins, cp.timer_ticks, len(rec)))
for slot, s in sorted(STARTS.items()):
    lo = s - 1
    hi = s + 2600
    sub = [r for r in rec if lo <= r[0] <= hi]
    print()
    print("== 槽%d 完整指令流（%d 条，从 ins=%d 起）==" % (slot, len(sub), s))
    for ins, pc, sp, lr in sub[:700]:
        print("   %-12d pc=0x%08X sp=0x%08X lr=0x%08X" % (ins, pc, sp, lr))
    if len(sub) > 700:
        print("   ...（共 %d 条）" % len(sub))
