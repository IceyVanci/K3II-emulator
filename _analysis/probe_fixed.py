
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=3000000)
print("ins=%d pc=%s stop=%s cpsr_fixes=%d" % (st["instructions"], st["pc"], st["stop_reason"], st["cpsr_fixes"]))
print("exc:", st["exceptions"]["counts"], "svc:", st["exceptions"]["svc_numbers"])
print("writes:", st["device_writes"], "console:", repr(st["console"][:200]))
for r in cpu.journal.records[-2:]:
    print("  #%d %s 0x%08X size=%d pc=0x%08X" % (r.seq, r.kind, r.addr, r.size, r.pc))
