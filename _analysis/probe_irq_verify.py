
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def go(period, number, start, n, watch):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.irq_period, cpu.irq_number, cpu.irq_start = period, number, start
    hits = {}
    def hook(uc, addr, size, user):
        hits[addr] = hits.get(addr, 0) + 1
    for a in watch:
        cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=a, end=a)
    st = cpu.run(max_ins=n)
    return st, hits

watch = (0x02000044, 0x02000050, 0x02151BAC, 0x022EC2F4)
base, hb = go(0, 5, 0, 900000, watch)
inj, hi = go(20000, 5, 160000, 900000, watch)
for tag, st, h in (("no-irq", base, hb), ("irq5/20k", inj, hi)):
    print("%-10s ins=%d journal=%d writes=%d console=%d exc=%s irq=%s"
          % (tag, st["instructions"], st["journal"], st["device_writes"],
             st["console_chars"], st["exceptions"]["counts"], st["irq"]))
    print("           hits:", {"0x%08X"%k: v for k, v in sorted(h.items())})
print("same console:", base["console"] == inj["console"])
print("console:", repr(inj["console"][:80]))
