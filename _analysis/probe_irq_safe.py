
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def go(period, number, start, n):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.irq_period, cpu.irq_number, cpu.irq_start = period, number, start
    hits = {}
    def hook(uc, addr, size, user):
        hits[addr] = hits.get(addr, 0) + 1
    for a in (0x02000044, 0x02151BAC, 0x022EC2F4):
        cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=a, end=a)
    st = cpu.run(max_ins=n)
    return st, hits

for tag, period, start in (("no-irq", 0, 0), ("irq5 from 2M", 50000, 2000000)):
    st, hits = go(period, 5, start, 2600000)
    print("%-12s ins=%d journal=%d writes=%d console=%d exc=%s irq=%s"
          % (tag, st["instructions"], st["journal"], st["device_writes"],
             st["console_chars"], st["exceptions"]["counts"], st["irq"]))
    print("             hits:", {"0x%08X"%k: v for k, v in sorted(hits.items())})
