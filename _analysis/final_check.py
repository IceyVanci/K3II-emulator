
import sys, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import diag
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=6000000)
print(json.dumps({k: st[k] for k in ("instructions","pc","stop_reason","error","journal","device_writes","console_chars")}, indent=1))
print("console:", repr(st["console"]))
print("exc:", st["exceptions"]["counts"], st["exceptions"]["svc_numbers"])
c = diag.classify(cpu, st)
print("classify:", c["kind"])
print("detail:", c["detail"])
print("loop:", c["loop"] if "loop" in c else None)
print("tailreads:", diag.tail_reads(cpu, 5))
