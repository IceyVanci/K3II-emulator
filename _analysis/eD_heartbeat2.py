
# -*- coding: utf-8 -*-
"""E-13：用正确的 hook 参数重测 C-Core 对 inter-core 共享区的写。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine import snapshot as S
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
host, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
h32 = lambda a: int.from_bytes(bytes(host.mu.mem_read(a,4)),"little")
print("宿主 A9: 0xC0001FF8=0x%08X 0xC0001FFC=0x%08X" % (h32(0xC0001FF8), h32(0xC0001FFC)))
core = SecondCore(host)
core.reset()
print("新建后:   0xC0001FF8=0x%08X" % (core.u32(0xC0001FF8) or 0))
hits = collections.Counter(); first = {}
def on_w(u, access, address, size, value, user):
    hits[address] += 1
    first.setdefault(address, (u.reg_read(15), value, size))
h = core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0xC0000000, end=0xC0010000)
for rnd in range(80):
    r = core.run(10_000)
    if r["reason"] != "count":
        print("停在 rnd=%d pc=0x%08X %s" % (rnd, r["pc"], r["reason"])); break
print()
print("=== 对 0xC0000000-0xC000FFFF 的写 ===")
for a in sorted(hits):
    pcp, v, sz = first[a]
    print("  0x%08X x%-4d 首次 pc=0x%08X 值=0x%08X size=%d" % (a, hits[a], pcp, v, sz))
if not hits: print("  （没有）")
print()
print("结束时 0xC0001FF8=0x%08X 0xC0001FFC=0x%08X" % (core.u32(0xC0001FF8) or 0, core.u32(0xC0001FFC) or 0))
