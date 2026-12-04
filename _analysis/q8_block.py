
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
GATE = 0x02544CB8
cap = []
def on_code(uc, address, size, user):
    if address == GATE and uc.reg_read(UC_ARM_REG_R1) == 0x80580100:
        r0 = uc.reg_read(UC_ARM_REG_R0)
        block = []
        for k in range(8):
            try:
                block.append(int.from_bytes(uc.mem_read(r0 + 4*k, 4), "little"))
            except Exception:
                block.append(None)
        cap.append((cpu.ins, r0, block,
                    uc.reg_read(UC_ARM_REG_SP), uc.reg_read(UC_ARM_REG_CPSR),
                    uc.reg_read(UC_ARM_REG_PC)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("captured:", len(cap))
for ins, r0, block, sp, cpsr, pc in cap:
    print("  ins=%d r0=0x%08X sp=0x%08X cpsr=0x%08X" % (ins, r0, sp, cpsr))
    for k, v in enumerate(block):
        print("     [r0+%02X] = %s" % (4*k, ("0x%08X" % v) if v is not None else "?"))

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    print("== 0x%08X ==" % start)
    off = start - BASE
    for i in md.disasm(img[off:off+n*4], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
dis(0x027DB330, 22)
