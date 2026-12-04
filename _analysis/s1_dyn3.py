# -*- coding: utf-8 -*-
"""s1_dyn3: attribute device READS to PCs for hot peripheral blocks (periodic-sampling census)."""
import sys, collections
sys.path.insert(0, ".")
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

IMG = open("_analysis/p0_image.bin", "rb").read()
MAX_INS = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000_000

BLOCKS = {
    "gpio_D0002":  (0xD0002000, 0xD0002040),
    "gpio_D0002b": (0xD0002100, 0xD0002140),
    "sric":        (0x30070000, 0x30071000),
    "codecbus":    (0x30013000, 0x30014000),
    "usio":        (0x30080000, 0x30081000),
}

c = Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable = True
stat = {k: (collections.Counter(), collections.defaultdict(set)) for k in BLOCKS}

def mk(name):
    cnt, vals = stat[name]
    def fn(uc, access, address, size, value, user):
        pc = uc.reg_read(UC_ARM_REG_PC)
        cnt[(pc, address)] += 1
        try:
            vals[(pc, address)].add(int.from_bytes(bytes(uc.mem_read(address, size)), "little"))
        except Exception:
            pass
    return fn

for name, (lo, hi) in BLOCKS.items():
    c.mu.hook_add(UC_HOOK_MEM_READ, mk(name), None, lo, hi - 1)

st = c.run(max_ins=MAX_INS)
print("stop:", st.get("stop_reason"), "ins:", c.ins, "wfi:", c.wfi_count, "irq:", c.irqs_taken)
for name in BLOCKS:
    cnt, vals = stat[name]
    tot = sum(cnt.values())
    print("[%s] 0x%08X..0x%08X reads=%d distinct(pc,addr)=%d" % (name, BLOCKS[name][0], BLOCKS[name][1], tot, len(cnt)))
    for (pc, addr), n in cnt.most_common(20):
        vs = sorted(vals[(pc, addr)])
        print("    pc=0x%08X addr=0x%08X x%-6d distinct_vals=%d %s" % (
            pc, addr, n, len(vs), ["0x%X" % v for v in vs[:8]]))
