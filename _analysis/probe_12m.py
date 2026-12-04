
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import diag
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=12000000)
print("ins=%d pc=%s stop=%s fixes=%d writes=%d console=%d" % (
    st["instructions"], st["pc"], st["stop_reason"], st["cpsr_fixes"],
    st["device_writes"], st["console_chars"]))
print("exc:", st["exceptions"]["counts"], st["exceptions"]["svc_numbers"])
print("tailpcs:", collections.Counter(cpu.tail_pc).most_common(6))
print("tailreads:", cpu.router.tail_reads(5))
print("--- last 12 device writes ---")
for pc, addr, val, size in cpu.router.log[-12:]:
    print("   pc=%08X addr=%08X val=%08X size=%d" % (pc, addr, val, size))
