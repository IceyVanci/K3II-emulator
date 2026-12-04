
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True
win = []
def on_code(uc, address, size, user):
    if 3_546_240 <= cpu.ins <= 3_546_420:
        win.append((cpu.ins, address, uc.reg_read(UC_ARM_REG_LR),
                    uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_CPSR)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("ins", st["instructions"], "window", len(win))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for ins, a, lr, r0, cpsr in win:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  %d %08X  %-28s lr=%08X r0=%08X m=%02X" % (ins, a, txt, lr, r0, cpsr & 0x1F))
