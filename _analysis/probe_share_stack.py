
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def go(share_stack, n=8000000):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    cpu.timer_enable = True
    cpu.timer_irq = 27
    if share_stack:
        orig = cpu.exc.enter
        def patched(kind):
            if kind == "irq":
                svc_sp = cpu.mu.reg_read(A.UC_ARM_REG_SP)
                orig(kind)
                cpu.mu.reg_write(A.UC_ARM_REG_SP, svc_sp)
            else:
                orig(kind)
        cpu.exc.enter = patched
    return cpu.run(max_ins=n)

for tag, share in (("independent", False), ("shared-stack", True)):
    st = go(share)
    print("%-14s ins=%-9d stop=%-20s ticks=%-3d taken=%-3d console=%d" % (
        tag, st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"], st["console_chars"]))
    print("               console: %r" % st["console"][:120])
