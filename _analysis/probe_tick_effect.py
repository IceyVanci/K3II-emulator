
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def run(period, start):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.irq_period, cpu.irq_number, cpu.irq_start = period, 5, start
    st = cpu.run(max_ins=900000)
    return cpu, st

ca, sa = run(0, 0)
cb, sb = run(4000, 655000)
wa = [x for x in ca.router.log]
wb = [x for x in cb.router.log]
print("writes without irq: %d ; with irq: %d" % (len(wa), len(wb)))
sa_set = {}
for pc, addr, val, size in wa:
    sa_set[(addr, val, size)] = sa_set.get((addr, val, size), 0) + 1
extra = []
for pc, addr, val, size in wb:
    extra.append((pc, addr, val, size))
print("last 12 writes in irq run:")
for e in extra[-12:]:
    print("   pc=%08X addr=%08X val=%08X size=%d" % e)
print()
print("irq stats:", sb["irq"], "exceptions:", sb["exceptions"]["counts"])
print("console same:", sa["console"] == sb["console"])
