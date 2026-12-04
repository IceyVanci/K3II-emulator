
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("STOP", st["stop_reason"], "ins", st["instructions"])
print("svc_numbers:", dict(cpu.exc.svc_numbers.most_common(20)))
print()
print("last 30 exception records (kind, number, lr, spsr, pc):")
for rec in cpu.exc.trace[-30:]:
    print("  ", rec if not isinstance(rec, dict) else {k: (("0x%08X" % v) if isinstance(v, int) and v > 0xFFFF else v) for k, v in rec.items()})
