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
SITES = {0x022F1E30:"f1e30", 0x022F1E3C:"f1e3c", 0x022F1E40:"builder", 0x022F1E4C:"bl_1280b0"}
ev=[]
def on_code(uc, addr, size, user):
    ev.append((cpu.ins, SITES[addr], addr, g("R0"), g("R1"), g("R2"), g("R3"), g("FP"), g("LR"), g("SP")))
for a in SITES:
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=a, end=a)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for e in ev:
    print("ins=%-8d %-10s @%08X r0=%08X r1=%08X r2=%08X r3=%08X fp=%08X lr=%08X sp=%08X" % e)
print("total", len(ev))
