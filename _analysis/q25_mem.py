
import sys, collections
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
for presets in ([], [(0x20040024, 1)]):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    for addr, v in presets:
        cpu.mu.mem_write(addr, v.to_bytes(4, "little"))
    cnt = collections.Counter()
    def on_code(uc, a, s, u):
        if cpu.ins > 5_000_000:
            cnt[a] += 1
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
    st = cpu.run(max_ins=8000000)
    tag = "preset24=1" if presets else "baseline"
    print("%-12s stop=%-18s ins=%d ticks=%d taken=%d wfi=%d console=%d" % (
        tag, st["stop_reason"], st["instructions"], st["timer_ticks"],
        st["irq"]["taken"], st["wfi"], st["console_chars"]))
    print("             console:", repr(st["console"][:160]))
    print("             top:", [(hex(a), n) for a, n in cnt.most_common(3)])
