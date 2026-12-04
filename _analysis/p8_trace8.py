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
SITES = {0x022EC154:"vec_undef", 0x022EC204:"vec_svc", 0x022EC27C:"vec_pabt",
         0x022EC28C:"vec_dabt", 0x022EC2A0:"vec_common", 0x022EC2C0:"vec_fiq",
         0x022F753C:"dump_entry", 0x022F76A8:"call_report"}
ev=[]
def on_code(uc, addr, size, user):
    ev.append((cpu.ins, SITES[addr], addr, g("R0"), g("R1"), g("IP"), g("LR"), g("SP")))
hs=[cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=a, end=a) for a in SITES]
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s console=%r" % (st["instructions"], st["stop_reason"], st["console"][:120]))
print()
print("### non-SVC vector hits ###")
ns = [e for e in ev if e[1] != "vec_svc"]
for e in ns[:40]:
    print("  ins=%-8d %-12s @%08X r0=%08X r1=%08X ip=%08X lr=%08X sp=%08X" % e)
print("  count", len(ns))
print()
print("### events with ins > 795000 (tail) ###")
for e in [x for x in ev if x[0] > 795000][:40]:
    print("  ins=%-8d %-12s @%08X r0=%08X r1=%08X ip=%08X lr=%08X sp=%08X" % e)
