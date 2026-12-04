
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()

# 1) 基线（定时器关闭）必须完全不变
c = Cpu(img, mode="strict", with_devices=True)
s = c.run(max_ins=4000000)
print("BASELINE ins=%d stop=%s console=%d writes=%d journal=%d" % (
    s["instructions"], s["stop_reason"], s["console_chars"], s["device_writes"], s["journal"]))

# 2) 定时器开（默认 irq=29），看能不能过那个自旋
c2 = Cpu(img, mode="strict", with_devices=True)
c2.timer_enable = True
s2 = c2.run(max_ins=8000000)
print("TIMER    ins=%d stop=%s ticks=%d taken=%d wfi=%d console=%d journal=%d" % (
    s2["instructions"], s2["stop_reason"], s2["timer_ticks"], s2["irq"]["taken"],
    s2["wfi"], s2["console_chars"], s2["journal"]))
if c2.journal.records:
    r = c2.journal.records[-1]
    print("   last journal: pc=0x%08X %s addr=0x%08X size=%d %s %s" % (
        r.pc, r.kind, r.addr, r.size, r.region, r.reason))
print("   0x20040024 =", int.from_bytes(c2.mu.mem_read(0x20040024,4),'little'))
