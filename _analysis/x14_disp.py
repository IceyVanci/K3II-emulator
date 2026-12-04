# -*- coding: utf-8 -*-
"""X-14：显示驱动到底有没有被执行过？
把我们静态找到的、引用 DPU 寄存器的那几个函数全部挂上去，看一次完整启动里各自命中多少。
顺带看几个已知的「显示/图像」区域入口。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WATCH = {
    0x024F366C: "DPU主寄存器组(16处)",
    0x024F41A8: "DPU层配置(7处)",
    0x024F4F78: "DPU层基址(7处)",
    0x02369C1C: "0x20800004",
    0x02594F84: "0x2080010C",
    0x02810ECC: "0x20800400",
    0x02871684: "0x20810100",
    0x020BBBD4: "0x20811000",
    0x022E00AC: "0x2080E7E4",
    0x024B73C0: "调用 0x024F41A8",
    0x02795764: "调用 0x024B73C0",
    0x02752074: "调用 0x02795764",
    0x0275307C: "调用 0x02752074",
    0x0275313C: "任务体 槽67",
    0x02714D8C: "调用 0x024F4F78 链",
    0x02714E1C: "任务体 槽66",
    0x02799D84: "任务体 槽65",
    0x02798394: "调用 0x02871684",
    0x02812FF4: "调用 0x02810ECC",
    0x02369E2C: "调用 0x02369C1C",
    0x024C805C: "0x20001A00 40处",
    0x0255018C: "0x20022400 50处",
    0x025B25AC: "0x20400781 22处",
    0x025B4600: "0x20522807 7处",
    0x0214C8A4: "已知高频包装(441次)",
    0x02150F78: "event_set 包装4",
    0x02150F60: "event_set 包装3",
}
class _NJ:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass
cp = Cpu(data, mode="strict", with_devices=True)
cp.journal = _NJ(); cp.timer_enable = True
hits = collections.Counter(); first = {}
def hook(u, address, size, user):
    n = WATCH.get(address)
    if not n: return
    hits[n] += 1
    if n not in first:
        first[n] = (cp.ins, cp.timer_ticks, u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_LR))
h = cp.mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
t0 = time.time()
cp._stop_reason = ""
cp.run(entry=0x02000200, max_ins=1_150_000_000)
cp.mu.hook_del(h)
print("跑到 ins=%d ticks=%d (%.0fs) stop=%s" % (cp.ins, cp.timer_ticks, time.time()-t0, cp._stop_reason))
print()
print("%-22s %-30s %s" % ("地址", "说明", "命中"))
for a, n in WATCH.items():
    f = first.get(n)
    print("0x%08X %-30s %8d %s" % (a, n, hits.get(n, 0),
          ("  首次 ins=%d t=%d r0=0x%08X lr=0x%08X" % f) if f else ""))
