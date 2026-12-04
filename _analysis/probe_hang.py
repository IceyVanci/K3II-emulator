
import sys, time
sys.path.insert(0, ".")
print("import", flush=True)
from k3ii.engine.cpu import Cpu
print("cpu class ok", flush=True)
img = open("_analysis/p0_image.bin","rb").read()
t=time.time()
cpu = Cpu(img, mode="strict", with_devices=True)
print("constructed in %.2fs" % (time.time()-t), flush=True)
t=time.time()
st = cpu.run(entry=0x02000200, max_ins=20000)
print("run done in %.2fs" % (time.time()-t), flush=True)
print(st["instructions"], st["pc"], st["stop_reason"], st["error"])
print(st["exceptions"])
