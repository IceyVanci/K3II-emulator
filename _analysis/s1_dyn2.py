# -*- coding: utf-8 -*-
"""s1_dyn2: fixed code hooks (user_data=None). Which code ranges actually run?"""
import sys, collections
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000_000

RANGES = {
    "switchcode":  (0x0209BB00, 0x0209E400),
    "csrvic":      (0x0209C5A0, 0x0209C7A0),
    "matsvc":      (0x0209BDA0, 0x0209C210),
    "sric":        (0x02820800, 0x02821400),
    "low0100":     (0x01000000, 0x01010000),
    "gpiohelper":  (0x02703B00, 0x02703C40),
    "swtestmode":  (0x0247D000, 0x0247D900),
    "opbutton":    (0x020A8B00, 0x020A9200),
}

c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
hits = {k: collections.Counter() for k in RANGES}

for name, (lo, hi) in RANGES.items():
    cnt = hits[name]
    def fn(uc, address, size, user, _cnt=cnt):
        _cnt[address] += 1
    c.mu.hook_add(UC_HOOK_CODE, fn, None, lo, hi - 1)

st = c.run(max_ins=MAX_INS)
print("stop_reason:", st.get("stop_reason"), "ins:", c.ins, "wfi:", c.wfi_count,
      "ticker:", c.timer_ticks, "irq taken:", c.irqs_taken)
for name in RANGES:
    cnt = hits[name]
    tot = sum(cnt.values())
    print("[%s] 0x%08X-0x%08X total=%d distinct=%d" % (name, RANGES[name][0], RANGES[name][1], tot, len(cnt)))
    for pc, n in cnt.most_common(10):
        print("     0x%08X x%d" % (pc, n))
print("--- DEVICE read census (only addresses that belong to a device) ---")
rows = []
for addr, n in c.router.reads.items():
    dev = c.router.find(addr)
    if dev is not None:
        rows.append((n, addr, dev.name))
rows.sort(reverse=True)
print("total device reads:", sum(r[0] for r in rows), "distinct:", len(rows))
for n, addr, nm in rows[:70]:
    print("   0x%08X %8d  %s" % (addr, n, nm))
print("--- reads NOT in device/image (RAM etc, top 20) ---")
rows2 = []
for addr, n in c.router.reads.items():
    if c.router.find(addr) is None:
        rows2.append((n, addr))
rows2.sort(reverse=True)
for n, addr in rows2[:20]:
    print("   0x%08X %8d" % (addr, n))
