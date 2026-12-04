
import sys
sys.path.insert(0, ".")
import unicorn.arm_const as A
print("CPSR", A.UC_ARM_REG_CPSR, "SPSR", getattr(A, "UC_ARM_REG_SPSR", None))
print("has INTR:", hasattr(__import__("unicorn"), "UC_HOOK_INTR"))
import unicorn
print("UC_HOOK_INTR =", unicorn.UC_HOOK_INTR)

from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
mu = cpu.mu
seen = []
mu.hook_add(unicorn.UC_HOOK_INTR, lambda uc, intno, user: (seen.append((intno, uc.reg_read(A.UC_ARM_REG_PC), uc.reg_read(A.UC_ARM_REG_CPSR))), uc.emu_stop()))
cpu.run(entry=0x02000200, max_ins=200000)
print("ins", cpu.ins, "seen", seen)
if seen:
    intno, pc, cpsr = seen[0]
    print("intno=%d pc=%08X cpsr=%08X mode=%02X T=%d" % (intno, pc, cpsr, cpsr & 0x1F, (cpsr>>5)&1))
# SCTLR
import struct
# read via hook is not possible after stop; use a code hook to capture SCTLR
print("---- probe SCTLR at each 1000 ins ----")
