
import sys, struct, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=4000000)
print("baseline ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
mu = cpu.mu

OBJ = 0x41800000
STK = 0x41810000
mu.mem_write(OBJ, bytes(0x10000))
# [obj + 0x9748] = 0x20000000  (IO_PRO 基址)
mu.mem_write(OBJ + 0x9748, struct.pack("<I", 0x20000000))
mu.reg_write(A.UC_ARM_REG_R0, OBJ)
mu.reg_write(A.UC_ARM_REG_R1, 0)
mu.reg_write(A.UC_ARM_REG_SP, STK)
mu.reg_write(A.UC_ARM_REG_LR, 0x022EC460)   # 返回后落进 WFI，不会乱跑
cpu.router.log.clear()
cpu.router.log_limit = 100000
seen = collections.Counter()
def h(uc, access, address, size, value, user):
    if 0x20000000 <= address < 0x20001000:
        seen[(address - 0x20000000, value)] += 1
mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
try:
    mu.emu_start(0x0266A4D0, 0, 0, 200000)
    ok = True
    err = None
except Exception as e:
    ok = False
    err = str(e)
print("call display-init: ok=%s err=%s pc=0x%08X" % (ok, err, mu.reg_read(A.UC_ARM_REG_PC)))
print("IO_PRO 写次数:", sum(seen.values()))
for (off, val), n in sorted(seen.items())[:20]:
    print("   +0x%03X <- 0x%08X  x%d" % (off, val, n))
