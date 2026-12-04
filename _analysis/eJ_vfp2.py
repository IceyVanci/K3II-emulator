
import sys, unicorn
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_FPEXC, UC_ARM_REG_R0
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
BASE = 0x00100000
SAMPLE = [("vadd.f32 s0,s0,s0", 0xEE300A00), ("vldr s0,[r0]", 0xED900A00),
          ("vstmia r0,{s0,s1}", 0xECC00A00), ("vld1.32 {d0},[r0]", 0xF420070F),
          ("vmov s0,s0", 0xEEB00A40), ("vldmia r0,{s0,s1,s2,s3}", 0xEC900A00)]
for fpexc in (0, 0x40000000):
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(BASE, 0x1000); uc.mem_map(0x40000000, 0x1000)
    print("--- FPEXC = 0x%08X ---" % fpexc)
    for name, word in SAMPLE:
        uc.mem_write(BASE, (0xEAFFFFFE).to_bytes(4,"little"))
        uc.mem_write(BASE+4, word.to_bytes(4,"little"))
        uc.mem_write(BASE+8, (0xEAFFFFFE).to_bytes(4,"little"))
        uc.reg_write(UC_ARM_REG_CPSR, 0x13|0xC0)
        uc.reg_write(UC_ARM_REG_R0, 0x40000000)
        try:
            uc.reg_write(UC_ARM_REG_FPEXC, fpexc)
        except Exception as e:
            print("    FPEXC 写不进:", str(e)[:40]); break
        uc.reg_write(UC_ARM_REG_PC, BASE+4)
        try:
            uc.emu_start(BASE+4, 0, count=1)
            print("    %-24s 执行成功" % name)
        except unicorn.UcError as e:
            print("    %-24s 失败: %s" % (name, str(e)[:44]))
