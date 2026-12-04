
import sys
sys.path.insert(0, ".")
import unicorn.arm_const as A
for n in ["UC_ARM_REG_CPSR","UC_ARM_REG_SPSR","UC_ARM_REG_SP","UC_ARM_REG_LR","UC_ARM_REG_PC",
          "UC_ARM_REG_R0","UC_ARM_REG_R12","UC_ARM_REG_R13","UC_ARM_REG_R14","UC_ARM_REG_R15"]:
    print(n, getattr(A, n, "N/A"))
