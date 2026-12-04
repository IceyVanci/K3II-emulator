
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def run(setbit0, n=30_000_000):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    if setbit0:
        for d in c.router.devices:
            if d.base in (0xC6000000, 0xC7000000):
                d.force[0x24] = d.force.get(0x24, 0) | 1
                d.set_word(0x24, d.word(0x24) | 1)
                c.mu.mem_write(d.base + 0x24, (d.word(0x24)).to_bytes(4, "little"))
    ex = set()
    def on_code(uc, a, s, u): ex.add(a)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    s = c.run(max_ins=n)
    uart = ""
    for d in c.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text()
    return s, len(ex), uart

for label, bit in (("bit0=0 (现状)", False), ("bit0=1 (试验)", True)):
    s, npc, uart = run(bit)
    print("%-16s ins=%-9d stop=%-18s console=%-4d distinct_pc=%d wfi=%d" % (
        label, s["instructions"], s["stop_reason"], len(uart), npc, s["wfi"]))
    print("                 console:", repr(uart[:120]))
