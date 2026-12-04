# -*- coding: utf-8 -*-
"""s1_flip: value-injection on reachable sampling points; compare execution fingerprint."""
import sys, collections, json
sys.path.insert(0, ".")
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 6000000
MODE = sys.argv[2] if len(sys.argv) > 2 else "base"

PATCHES = {
  "base": {},
  "codec": {
    0x02754DDC: (0x30013000, 0x31), 0x02754DF4: (0x30013000, 0x31),
    0x02754F90: (0x30013000, 0x31), 0x02754FDC: (0x30013000, 0x31),
    0x02755000: (0x30013000, 0x31), 0x02755014: (0x30013000, 0x31),
  },
  "gpio": {
    0x02703B88: (0xD0002020, 0xFFFF), 0x02703BB4: (0xD0002020, 0xFFFF),
  },
  "sric": {
    0x02820CD8: (0x30070000, 0xFFFFFFFF), 0x02820CE4: (0x30070000, 0xFFFFFFFF),
    0x02820CC0: (0x3007010C, 0xFFFFFFFF), 0x02820D60: (0x3007010C, 0xFFFFFFFF),
    0x02820D6C: (0x3007010C, 0xFFFFFFFF), 0x02820D14: (0x30070108, 0x0),
    0x02820D24: (0x30070108, 0x0), 0x02820D34: (0x30070118, 0xFFFFFFFF),
    0x02820D40: (0x30070118, 0xFFFFFFFF), 0x02820D50: (0x30070118, 0xFFFFFFFF),
    0x02820BAC: (0x30070118, 0xFFFFFFFF), 0x02820BBC: (0x30070118, 0xFFFFFFFF),
  },
}

c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
pat = dict(PATCHES.get(MODE, {}))
applied = collections.Counter()

def hook(uc, address, size, user):
    p = pat.get(address)
    if p is None:
        return
    addr, val = p
    try:
        uc.mem_write(addr, val.to_bytes(4, "little"))
        applied[address] += 1
    except Exception:
        pass

if pat:
    c.mu.hook_add(UC_HOOK_CODE, hook, None, min(pat), max(pat))
st = c.run(max_ins=MAX_INS)
reads = collections.Counter()
for a, n in c.router.reads.items():
    if c.router.find(a) is not None:
        reads[a] += n
sig = {
    "mode": MODE,
    "console": st.get("console"),
    "wfi": c.wfi_count, "ticks": c.timer_ticks, "irqs": c.irqs_taken,
    "svc": st.get("exceptions", {}).get("counts"),
    "dev_reads_total": sum(c.router.reads.values()),
    "dev_reads_top": [["0x%08X" % a, n] for a, n in reads.most_common(10)],
    "dev_writes": c.router.writes,
    "log_len": len(c.router.log),
    "tail_pc": ["0x%08X" % p for p in list(c.tail_pc)[-6:]],
    "applied": {"0x%08X" % k: v for k, v in applied.items()},
}
print(json.dumps(sig, ensure_ascii=False))