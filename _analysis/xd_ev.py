# -*- coding: utf-8 -*-
"""X-11：两件事
  A) 从检查点读每个阻塞任务的「等待掩码 / 等待模式 / 结果指针」—— TCB+0x54/+0x58/+0x5C
  B) 动态确认：event_set(0x0212A6E0) 及其 5 个上层包装，在一次完整启动里到底有没有被调用
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
OB = 0x40A01808

print("=" * 76)
print("A) 检查点里 86 个阻塞任务的等待参数（TCB+0x54 掩码 / +0x58 模式 / +0x5C 结果指针）")
print("=" * 76)
cpu, _ = S.restore(open(IMG, "rb").read(), S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
def r8(a):  return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1
masks = collections.Counter()
for s in range(NSLOT):
    t = TB + s*ST
    try: st = r8(t+0x3B)
    except Exception: break
    if st != 2: continue
    w = r32(t+0x4C)
    mk, fl, rp = r32(t+0x54), r32(t+0x58), r32(t+0x5C)
    ev = r32(w+0x1C) if OB <= w < OB+0x4000 else 0
    masks[(mk, fl)] += 1
    print("  槽%2d obj=0x%08X(id=%3d) 掩码=0x%08X 模式=0x%03X 结果指针=0x%08X 当前事件位=0x%08X"
          % (s, w, (w-OB)//0x20+1 if OB <= w < OB+0x4000 else -1, mk, fl, rp, ev))
print()
print("  (掩码, 模式) 直方图: %s" % dict(masks))

print()
print("=" * 76)
print("B) 动态：事件投递 API 在完整启动中的命中次数")
print("=" * 76)
WATCH = {0x0212A6E0: "event_set(句柄,位)", 0x0212A650: "event_clear2", 0x0212A5C4: "event_clear(句柄)",
         0x0212A9C8: "event_wait?", 0x0212A950: "event_wait2", 0x0212A908: "event_clear3",
         0x0214D2D8: "包装1", 0x0214E030: "包装2", 0x02150F60: "包装3", 0x02150F78: "包装4",
         0x02150FF0: "包装5", 0x0214C8A4: "包装c1", 0x0214CCF0: "包装c2", 0x0214D0CC: "包装c3",
         0x0214E774: "包装c4", 0x02150F18: "包装c5", 0x0214CC20: "包装w1", 0x0214DE40: "包装w2",
         0x02150F34: "包装w3", 0x0213F008: "make_ready(0)", 0x0213F068: "make_ready(值)",
         0x0213F138: "dispatch", 0x0213F3D8: "wait_try", 0x0213F2F8: "wait2", 0x0213F190: "wait_timeout",
         0x0213F200: "wait_timeout2", 0x0213F270: "wake_all"}
class _NJ:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass
cp = Cpu(open(IMG, "rb").read(), mode="strict", with_devices=True)
cp.journal = _NJ()
cp.timer_enable = True
hits = collections.Counter(); first = {}
def hook(u, address, size, user):
    n = WATCH.get(address)
    if not n: return
    hits[n] += 1
    if n not in first:
        first[n] = (cp.ins, cp.timer_ticks, u.reg_read(UC_ARM_REG_LR),
                    u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_R1))
lohi = [min(WATCH), max(WATCH)]
h = cp.mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
t0 = time.time()
cp._stop_reason = ""
cp.run(entry=0x02000200, max_ins=1_150_000_000)
cp.mu.hook_del(h)
print("跑到 ins=%d ticks=%d (%.0fs)" % (cp.ins, cp.timer_ticks, time.time()-t0))
for a, n in WATCH.items():
    f = first.get(n)
    extra = ("  首次: ins=%d t=%d lr=0x%08X r0=0x%08X r1=0x%08X" % f) if f else ""
    print("  0x%08X %-16s %8d 次%s" % (a, n, hits.get(n, 0), extra))
