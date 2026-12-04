
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 100000, 5, 1000000
st = cpu.run(max_ins=20000000)
print("ins=%d stop=%s wfi=%d taken=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["wfi"], st["irq"]["taken"], st["console_chars"]))
print("=== console ===")
print(st["console"])
print("=== end ===")

cpu2 = Cpu(img, mode="strict", with_devices=True)
st2 = cpu2.run(max_ins=20000000)
print("no-irq: ins=%d stop=%s" % (st2["instructions"], st2["stop_reason"]))
for r in cpu2.journal.records[-2:]:
    print("  #%d %s 0x%08X pc=0x%08X" % (r.seq, r.kind, r.addr, r.pc))
