# -*- coding: utf-8 -*-
"""X-13：核心假设 —— 带超时的等待（923 次）为什么不到期？
检查 TCB+0xB4（超时值）/ +0xB8（已累计）与全局「当前时间」，以及超时检查函数 0x021365A0 是否被调用。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
data = open(IMG, "rb").read()
TIME_GLOBAL = 0x021369D0   # 0x021365C0: ldr r2,[pc,#0x40c]

print("== A. 检查点里各任务的超时字段 ==")
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
def r8(a): return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1
print("   全局时间字 0x%08X = %d" % (TIME_GLOBAL, r32(TIME_GLOBAL)))
cnt = collections.Counter()
for s in range(NSLOT):
    t = TB + s*ST
    try: st = r8(t+0x3B)
    except Exception: break
    if st == 0: continue
    b4, b8 = r32(t+0xB4), r32(t+0xB8)
    cnt[(b4 > 0, b8 > 0)] += 1
    if b4 or s in (65, 66, 67):
        print("   槽%2d st=0x%02X 超时值(+0xB4)=%d 已累计(+0xB8)=%d" % (s, st, b4, b8))
print("   (超时值>0, 已累计>0) 分布: %s" % dict(cnt))

print()
print("== B. 完整启动里这些超时相关函数被调用了多少次 ==")
WATCH = {0x021365A0: "超时检查", 0x0213F200: "带超时等待A", 0x0213F190: "带超时等待B",
         0x02139C70: "定时轮注册A", 0x02139BBC: "定时轮注册B", 0x0213CFE0: "超时到期处理",
         0x0213CEAC: "唤醒/插入", 0x021366E8: "让出", 0x02136664: "启动任务", 0x021365E0: "唤醒处理",
         0x02145000: "?", 0x02144078: "定时器写基址"}
class _NJ:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass
cp = Cpu(data, mode="strict", with_devices=True)
cp.journal = _NJ()
cp.timer_enable = True
hits = collections.Counter(); first = {}; last = {}
def hook(u, address, size, user):
    n = WATCH.get(address)
    if not n: return
    hits[n] += 1
    r = (cp.ins, cp.timer_ticks, u.reg_read(UC_ARM_REG_R0), u.reg_read(UC_ARM_REG_LR))
    if n not in first: first[n] = r
    last[n] = r
h = cp.mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
t0 = time.time()
cp._stop_reason = ""
cp.run(entry=0x02000200, max_ins=1_150_000_000)
cp.mu.hook_del(h)
print("   跑到 ins=%d ticks=%d (%.0fs)  全局时间字=%d"
      % (cp.ins, cp.timer_ticks, time.time()-t0, r32(TIME_GLOBAL) if False else
         int.from_bytes(bytes(cp.mu.mem_read(TIME_GLOBAL, 4)), "little")))
for a, n in WATCH.items():
    f, l = first.get(n), last.get(n)
    print("   0x%08X %-12s %8d 次   首次 ins=%s   末次 ins=%s" %
          (a, n, hits.get(n, 0), f[0] if f else "-", l[0] if l else "-"))
print()
print("   最后一次「带超时等待」的参数: %s" % (last.get("带超时等待A"),))
print("   最后一次「超时检查」的参数: %s" % (last.get("超时检查"),))
