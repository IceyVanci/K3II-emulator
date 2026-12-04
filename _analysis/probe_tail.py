
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(entry=0x02000200, max_ins=2000000)
print("ins", st["instructions"], st["stop_reason"], st["pc"])
print("tail PCs:", [("0x%08X"%p, c) for p, c in collections.Counter(cpu.tail_pc).most_common(8)])
print("tail reads:", cpu.router.tail_reads(6))
