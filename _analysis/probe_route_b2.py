
import sys, struct, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
mu = cpu.mu
STK = 0x41810000
ARG = 0x41820000
mu.mem_write(STK - 0x2000, bytes(0x4000))
mu.mem_write(ARG, bytes(0x1000))
seen = collections.Counter()
def h(uc, access, address, size, value, user):
    if 0x20000000 <= address < 0x20002000:
        seen[(address - 0x20000000, value)] += 1
mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
for tag, (r0, r1, r2, pc) in {
    "直接 0x26C2550": (0x20000000, ARG, 0, 0x26C2550),
}.items():
    mu.reg_write(A.UC_ARM_REG_R0, r0)
    mu.reg_write(A.UC_ARM_REG_R1, r1)
    mu.reg_write(A.UC_ARM_REG_R2, r2)
    mu.reg_write(A.UC_ARM_REG_SP, STK)
    mu.reg_write(A.UC_ARM_REG_LR, 0x022EC460)
    try:
        mu.emu_start(pc, 0, 0, 100000)
        err = None
    except Exception as e:
        err = str(e)
    print("%s: err=%s pc=0x%08X IO_PRO写=%d" % (tag, err, mu.reg_read(A.UC_ARM_REG_PC), sum(seen.values())))
    for (off, val), n in sorted(seen.items())[:20]:
        print("   +0x%03X <- 0x%08X x%d" % (off, val, n))
