import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def run(with_timer):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    if with_timer:
        cpu.timer_enable = True
        cpu.timer_irq = 27
    g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
    SITES = {0x022EC154:"vec_undef", 0x022EC204:"vec_svc", 0x022EC27C:"vec_pabt",
             0x022EC28C:"vec_dabt", 0x022EC2A0:"vec_common", 0x022EC2C0:"vec_fiq",
             0x022F753C:"dump_entry", 0x022F76A8:"call_report"}
    ev=[]
    def on_code(uc, addr, size, user):
        ev.append((cpu.ins, SITES[addr], addr, g("R0"), g("R1"), g("R2"), g("R3"), g("IP"), g("LR"), g("SP")))
    hs=[]
    for a in SITES:
        hs.append(cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=a, end=a))
    st = cpu.run(max_ins=3000000)
    print("### timer=%s  ins=%d stop=%s console=%d" % (with_timer, st["instructions"], st["stop_reason"], st["console_chars"]))
    print("    console=%r" % st["console"][:120])
    for e in ev[:20]:
        print("    ins=%-8d %-12s @%08X r0=%08X r1=%08X r2=%08X r3=%08X ip=%08X lr=%08X sp=%08X" % e)
    print("    total hits", len(ev))
    print()

run(False)
run(True)
