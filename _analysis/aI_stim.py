
import sys, time
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def run(val):
    c = Cpu(img, mode="strict", with_devices=True)
    c.timer_enable = True
    if val is not None:
        c.mu.mem_write(0xD0002020, val.to_bytes(4, "little"))
    ex = set()
    def on_code(uc, a, s, u): ex.add(a)
    c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    t0 = time.time()
    st = c.run(max_ins=1_140_000_000)
    uart = ""
    for d in c.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text()
    return st, len(ex), uart, time.time()-t0

for val in (None, 0x1, 0xFF, 0xFFFF):
    st, npc, uart, el = run(val)
    print("0xD0002020=%-8s ins=%d stop=%-18s console=%d distinct_pc=%d (%.1fs)" % (
        ("?" if val is None else hex(val)), st["instructions"], st["stop_reason"],
        len(uart), npc, el))
    print("      console:", repr(uart[:80]))
