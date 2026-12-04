# -*- coding: utf-8 -*-
"""X-18：SVC（系统调用）全景
  A) 静态：镜像里所有 svc #N 的站点、编号、所属函数
  B) 动态：完整启动里每个 svc 编号被执行了多少次
"""
import sys, os, collections, bisect, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000; N = len(data)

sites = {}   # addr -> imm
byfunc = collections.defaultdict(collections.Counter)
for o in range(0, N - 4, 4):
    w = int.from_bytes(data[o:o+4], "little")
    if (w & 0xFF000000) != 0xEF000000: continue
    sites[BASE + o] = w & 0xFFFFFF

def sxt(v, b): return v - (1 << b) if v & (1 << (b-1)) else v
callers = collections.defaultdict(set)
for o in range(0, N - 4, 4):
    w = int.from_bytes(data[o:o+4], "little")
    if (w & 0x0F000000) != 0x0B000000: continue
    site = BASE + o
    tgt = (site + 8 + (sxt(w & 0xFFFFFF, 24) << 2)) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N: callers[tgt].add(site)
funcs = sorted(callers)
def encl(s):
    i = bisect.bisect_right(funcs, s) - 1
    return funcs[i] if i >= 0 else None

print("== A. 静态 SVC 站点 ==")
print("   共 %d 个 svc 站点，编号分布 %s" % (len(sites), dict(sorted(collections.Counter(sites.values()).items()))))
for a, imm in sorted(sites.items()):
    byfunc[encl(a)][imm] += 1
print("   按所属函数（前 30 个函数）:")
for f, c in sorted(byfunc.items(), key=lambda kv: -sum(kv[1].values()))[:30]:
    print("      函数 0x%08X  编号 %s" % (f, dict(sorted(c.items()))))

print()
print("== B. 动态：每个 svc 编号执行次数 ==")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
class _NJ:
    def __init__(self): self.records = []
    def add(self, **kw): return None
    def write_jsonl(self, path): pass
cp = Cpu(data, mode="strict", with_devices=True)
cp.journal = _NJ(); cp.timer_enable = True
hits = collections.Counter(); first = {}
def hook(u, address, size, user):
    imm = sites.get(address)
    if imm is None: return
    hits[imm] += 1
    if imm not in first: first[imm] = (cp.ins, cp.timer_ticks, address)
h = cp.mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
t0 = time.time()
cp._stop_reason = ""
cp.run(entry=0x02000200, max_ins=1_150_000_000)
cp.mu.hook_del(h)
print("   跑到 ins=%d ticks=%d (%.0fs)" % (cp.ins, cp.timer_ticks, time.time()-t0))
print("   终止=%s" % cp._stop_reason)
for imm in sorted(set(sites.values()) | set(hits)):
    f = first.get(imm)
    print("   svc #%-3d (0x%02X)  %8d 次  %s" % (imm, imm, hits.get(imm, 0),
          ("首次 ins=%d t=%d 站点 0x%08X" % f) if f else ""))
print()
print("   已用编号: %s" % sorted(hits))
print("   从未使用: %s" % sorted(set(sites.values()) - set(hits)))
