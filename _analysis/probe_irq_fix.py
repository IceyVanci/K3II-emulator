
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number = 5000, 5
hits = {}
def hook(uc, addr, size, user):
    hits[addr] = hits.get(addr, 0) + 1
for a in (0x02000044, 0x02000060, 0x022EC2F4):
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=a, end=a)
st = cpu.run(max_ins=800000)
print("irq:", st["irq"], "exc:", st["exceptions"]["counts"], "console:", repr(st["console"][:60]))
print("journal:", st["journal"], "writes:", st["device_writes"])
print("hits:", {hex(k): v for k, v in hits.items()})
