import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from unicorn.arm_const import *
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img,mode="discovery",with_devices=True)
st=cpu.run(max_ins=4000000)
mu=cpu.mu
print("stop pc=%08X  ins=%d" % (mu.reg_read(UC_ARM_REG_PC), st["instructions"]))
for name,r in (("r0",UC_ARM_REG_R0),("r1",UC_ARM_REG_R1),("r2",UC_ARM_REG_R2),("r3",UC_ARM_REG_R3),
               ("r4",UC_ARM_REG_R4),("r5",UC_ARM_REG_R5),("r6",UC_ARM_REG_R6),("r7",UC_ARM_REG_R7),
               ("r8",UC_ARM_REG_R8),("r9",UC_ARM_REG_R9),("r10",UC_ARM_REG_R10),("r11/fp",UC_ARM_REG_R11),
               ("r12/ip",UC_ARM_REG_R12),("sp",UC_ARM_REG_SP),("lr",UC_ARM_REG_LR),("cpsr",UC_ARM_REG_CPSR)):
    print("  %-8s = %08X" % (name, mu.reg_read(r)))
fp=mu.reg_read(UC_ARM_REG_R11)
try:
    print("  [fp] = %08X" % int.from_bytes(mu.mem_read(fp,4),"little"))
except Exception as e:
    print("  [fp] read failed:", e)
