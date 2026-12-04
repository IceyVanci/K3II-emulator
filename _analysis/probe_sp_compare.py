
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
orig = cpu.exc.enter
ev = []
def patched(kind):
    if kind == "irq":
        svc_sp = cpu.mu.reg_read(A.UC_ARM_REG_SP)
        orig(kind)
        irq_sp = cpu.mu.reg_read(A.UC_ARM_REG_SP)
        ev.append((cpu.ins, svc_sp, irq_sp, cpu.mu.reg_read(A.UC_ARM_REG_CPSR) & 0x1F))
        return
    orig(kind)
cpu.exc.enter = patched
st = cpu.run(max_ins=2000000)
print("ins=%d ticks=%d taken=%d" % (st["instructions"], st["timer_ticks"], st["irq"]["taken"]))
for ins, ssp, isp, m in ev:
    print("  ins=%d svc_sp=0x%08X -> irq_sp=0x%08X mode=%02X" % (ins, ssp, isp, m))
