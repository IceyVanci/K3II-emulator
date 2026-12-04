import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
RD = lambda a, n=4: int.from_bytes(bytes(cpu.mu.mem_read(a, n)), "little")

cpu.run(max_ins=799900)
pc0 = g("PC")
print("phase A done ins=%d pc=%08X" % (cpu.ins, pc0))

trace = []
def on_code(uc, addr, size, user):
    trace.append((cpu.ins, addr, g("R0"), g("R1"), g("R2"), g("IP"), g("LR"), g("SP")))
def on_report(uc, addr, size, user):
    print()
    print("*** report_notify entered at ins=%d, dumping DSP ctx 0x40A0DDA4 ***" % cpu.ins)
    for i in range(0, 0x24, 4):
        print("    0x%08X = %08X" % (0x40A0DDA4 + i, RD(0x40A0DDA4 + i)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_report, begin=0x0261604C, end=0x0261604C)
st = cpu.run(entry=pc0, max_ins=800320)
print("phase B ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("trace len", len(trace))
print()
for t in trace:
    if 799990 <= t[0] <= 800240:
        print("  ins=%-8d pc=%08X r0=%08X r1=%08X r2=%08X ip=%08X lr=%08X sp=%08X" % t)
