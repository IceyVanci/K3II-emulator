# -*- coding: utf-8 -*-
"""s1_dyn6: long run (default 1.2e9) - do the switch/UI services EVER execute?"""
import sys, collections
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 1_200_000_000

RANGES = {
    "switchsvc":   (0x0209BB00, 0x0209E400),
    "switchinfo":  (0x02074D00, 0x02075000),
    "swtestmode":  (0x0247D000, 0x0247D900),
    "opbutton":    (0x020A8A00, 0x020A9300),
    "sricdrv":     (0x028209C0, 0x02821000),
    "sric_low":    (0x02820000, 0x02820780),
    "uishow":      (0x0207A000, 0x0207A600),
}
c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
hits = {k: collections.Counter() for k in RANGES}
for name, (lo, hi) in RANGES.items():
    cnt = hits[name]
    def fn(uc, address, size, user, _c=cnt):
        _c[address] += 1
    c.mu.hook_add(UC_HOOK_CODE, fn, None, lo, hi - 1)
st = c.run(max_ins=MAX_INS)
print("stop:", st.get("stop_reason"), "ins:", c.ins, "wfi:", c.wfi_count,
      "ticks:", c.timer_ticks, "irq:", c.irqs_taken, "svc:", st.get("exceptions", {}).get("counts"))
for name in RANGES:
    cnt = hits[name]
    print("[%s] 0x%08X-0x%08X total=%d distinct=%d %s" % (
        name, RANGES[name][0], RANGES[name][1], sum(cnt.values()), len(cnt),
        [("0x%08X" % pc, n) for pc, n in cnt.most_common(6)]))
print("console:", repr(st.get("console")))
print("device reads total:", sum(c.router.reads.values()), "distinct:", len(c.router.reads))
rows = []
for addr, n in c.router.reads.items():
    if c.router.find(addr) is not None:
        rows.append((n, addr, c.router.find(addr).name))
rows.sort(reverse=True)
for n, addr, nm in rows[:25]:
    print("   0x%08X %8d %s" % (addr, n, nm))
