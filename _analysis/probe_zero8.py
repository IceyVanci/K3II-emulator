
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SPSR
img = open("_analysis/p0_image.bin","rb").read()

def run_with(target_pc, do_extra, limit=3):
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.exc.limit = limit
    seen = []
    def hook(uc, intno, user):
        pc = uc.reg_read(UC_ARM_REG_PC)
        seen.append((intno, pc))
        if intno == 2:
            if do_extra:
                cpsr = uc.reg_read(UC_ARM_REG_CPSR)
                uc.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | 0x13 | 0x80 | 0x100)
                uc.reg_write(UC_ARM_REG_SPSR, cpsr)
                uc.reg_write(UC_ARM_REG_LR, pc)
            uc.reg_write(UC_ARM_REG_PC, target_pc)
            seen.append(("set", target_pc))
        else:
            if len(seen) > 6: uc.emu_stop()
    cpu.exc._on_intr = hook
    # rebind by reinstalling
    cpu.mu.hook_add(unicorn.UC_HOOK_INTR, hook)
    st = cpu.run(entry=0x02000200, max_ins=200000)
    return st, seen

for tag, tgt, extra in [("pc=0x08 full", 0x08, True),
                        ("pc=0x08 nopsr", 0x08, False),
                        ("pc=0x02000008 full", 0x02000008, True)]:
    st, seen = run_with(tgt, extra)
    print("%-22s ins=%d stop=%s first=%s" % (tag, st["instructions"], st["stop_reason"], seen[:6]))
