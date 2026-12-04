
import sys, time
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.exc.limit = 6
pcs = []
armed = [False]
def on_code(uc, addr, size, user):
    if armed[0] and len(pcs) < 40:
        pcs.append(addr)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
# arm after the svc
def arm_at(uc, addr, size, user):
    if addr == 0x022ECD28:
        armed[0] = True
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, arm_at, begin=0x022ECD28, end=0x022ECD28)
t = time.time()
st = cpu.run(entry=0x02000200, max_ins=200000)
print("elapsed %.2f" % (time.time()-t))
print("ins", st["instructions"], st["stop_reason"], st["error"])
print("exc", st["exceptions"]["counts"], st["exceptions"]["svc_numbers"], "total", cpu.exc.total)
for e in st["exceptions"]["first_trace"][:8]: print("  ", e)
print("first PCs after svc:", ["0x%08X"%a for a in pcs[:30]])
