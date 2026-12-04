import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

def trial(target_pc, stop_at=780000):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
    cpu.run(max_ins=stop_at)
    cpu._stop_reason = ""
    before = cpu.ins
    # deliver a prefetch abort as if a fetch at target_pc had faulted
    cpu.mu.reg_write(A.UC_ARM_REG_PC, target_pc)
    cpu.exc.enter("pabt")
    st = cpu.run(entry=g("PC"), max_ins=before + 400000)
    return before, st

for tgt in (0x00000020, 0x00123456):
    before, st = trial(tgt)
    print("faked fault PC=0x%08X at ins=%d -> ins=%d stop=%s" % (tgt, before, st["instructions"], st["stop_reason"]))
    print("   console=%r" % st["console"][:160])
    print()
