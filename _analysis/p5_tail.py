import sys, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s pc=%s" % (st["instructions"], st["stop_reason"], st["pc"]))
print("\n--- last 80 executed PCs ---")
tp=list(cpu.tail_pc)
for i in range(max(0,len(tp)-80), len(tp)):
    print("   %08X" % tp[i])
print("\n--- last 25 device writes (pc, addr, value, size) ---")
for r in cpu.router.log[-25:]:
    print("   pc=%08X addr=%08X val=%08X size=%d" % r)
print("\n--- tail reads (last window) hot ---")
for a,v in cpu.router.tail_reads(10): print("   ", a, v)
print("\n--- console ---")
for d in cpu.router.devices:
    if hasattr(d,"get_text"): print(repr(d.get_text()))
