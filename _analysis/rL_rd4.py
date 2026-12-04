
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_READ, UC_HOOK_MEM_READ
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
pcs = collections.Counter()
samples = []
def on_r(uc, access, address, size, value, user):
    if address == 0x30013004:
        pc = uc.reg_read(UC_ARM_REG_PC)
        pcs[pc] += 1
        if len(samples) < 4:
            samples.append((c.ins, pc, uc.reg_read(UC_ARM_REG_LR)))
c.mu.hook_add(UC_HOOK_MEM_READ, on_r)
s = c.run(max_ins=20000000)
print("ins=%d console=%d" % (s["instructions"], s["console_chars"]))
print("readers of 0x30013004:", [(hex(k), v) for k, v in pcs.most_common(6)])
print("samples:", samples)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for pc in list(pcs)[:2]:
    print("== around reader 0x%08X ==" % pc)
    lo = pc - 0x20
    off = lo - 0x02000000
    for i in md.disasm(img[off:off+0x30], lo):
        print("   %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
