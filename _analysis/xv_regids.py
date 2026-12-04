import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R12, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_CPSR)
print("R0=%d R12=%d SP=%d LR=%d PC=%d CPSR=%d" % (UC_ARM_REG_R0, UC_ARM_REG_R12,
      UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_CPSR))
