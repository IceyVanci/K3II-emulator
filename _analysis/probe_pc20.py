
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 100000, 5, 1000000
trace = []
state = {"on": False}
def arm(uc, addr, size, user):
    state["on"] = True
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, arm, begin=0x022EC460, end=0x022EC460)
def h(uc, addr, size, user):
    if state["on"] and len(trace) < 60:
        g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
        trace.append((addr, g("CPSR"), g("LR"), g("IP"), g("R3")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=2500000)
print("ins=%d stop=%s wfi=%d taken=%d" % (st["instructions"], st["stop_reason"], st["wfi"], st["irq"]["taken"]))
print("console:", repr(st["console"]))
for addr, cpsr, lr, ip, r3 in trace:
    print("  pc=%08X cpsr=%08X mode=%02X I=%d lr=%08X ip=%08X r3=%08X"
          % (addr, cpsr, cpsr & 0x1F, (cpsr>>7)&1, lr, ip, r3))
