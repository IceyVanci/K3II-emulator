# -*- coding: utf-8 -*-
"""s1_dyn1: does the CSwitchService/CMatrixSwitchService code ever run?  + device read census.

Ranges hooked: switch-service code, SRIC driver code, low 0x01000000 page.
"""
import sys, collections
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000_000

RANGES = {
    "switchcode":  (0x0209BC00, 0x0209E000),
    "switchinfo":  (0x0209CF00, 0x0209D400),
    "sric":        (0x02820800, 0x02821400),
    "low0100":     (0x01000000, 0x01010000),
    "gpiohelper":  (0x02703B00, 0x02703C40),
    "swtestmode":  (0x0247D000, 0x0247D900),
}

c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
hits = {k: collections.Counter() for k in RANGES}
calls = collections.Counter()     # pc -> bl target count is unavailable; use entry pcs

def mk(name):
    cnt = hits[name]
    def fn(uc, address, size, user):
        cnt[address] += 1
    return fn

for name, (lo, hi) in RANGES.items():
    c.mu.hook_add(UC_HOOK_CODE, mk(name), lo, hi - 1)

c.router.track_sites = True
st = c.run(max_ins=MAX_INS)
print("stop:", st, "ins:", c.ins)
for name in RANGES:
    cnt = hits[name]
    tot = sum(cnt.values())
    print("[%s] total=%d distinct=%d" % (name, tot, len(cnt)))
    for pc, n in cnt.most_common(24):
        print("    0x%08X  x%d" % (pc, n))
print("--- device read census (addr -> count) ---")
tot = sum(c.router.reads.values())
print("total device reads:", tot, "distinct addrs:", len(c.router.reads))
for addr, n in c.router.reads.most_common(60):
    dev = c.router.find(addr)
    print("  0x%08X  %6d  %s" % (addr, n, dev.name if dev else "?"))
print("--- read_sites by device ---")
for name, pcs in sorted(c.router.read_sites.items()):
    print("  %-18s npc=%d  %s" % (name, len(pcs), ["0x%08X" % p for p in sorted(pcs)][:12]))
print("--- tail reads ---")
for r in c.router.tail_reads(20):
    print("  ", r)
