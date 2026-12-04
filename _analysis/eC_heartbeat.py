
# -*- coding: utf-8 -*-
"""E-12：M2 的心跳 —— C-Core 会不会写 0xC0001FF8（它对 A9 的应答）？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from k3ii.engine import snapshot as S
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
host, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
core = SecondCore(host)
core.reset()
hits = collections.Counter()
first = {}
def on_w(u, access, address, size, value, user):
    if 0xC0000000 <= address < 0xC0010000:
        hits[address] += 1
        first.setdefault(address, (u.reg_read(15), value))
core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w, 1, 0, 0xC0000000, 0xC0010000)
for rnd in range(60):
    r = core.run(10_000)
    if r["reason"] != "count":
        print("停在 rnd=%d pc=0x%08X %s" % (rnd, r["pc"], r["reason"])); break
print()
print("=== C-Core 对核间共享区 0xC0000000-0xC000FFFF 的写 ===")
for a in sorted(hits):
    pcp, v = first[a]
    print("  0x%08X x%-4d 首次 pc=0x%08X 值=0x%08X" % (a, hits[a], pcp, v))
if not hits:
    print("  （一次都没写）")
print()
print("  0xC0001FF8 当前 = 0x%08X   0xC0001FFC 当前 = 0x%08X"
      % (core.u32(0xC0001FF8) or 0, core.u32(0xC0001FFC) or 0))
