
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.wait_sites = set()          # 让 Unicorn 自己处理 wfi，好观察调用点
tail = collections.deque(maxlen=40)
def h(uc, addr, size, user):
    if addr in (0x022EC460, 0x02151A2C):
        tail.append((addr, uc.reg_read(A.UC_ARM_REG_LR), uc.reg_read(A.UC_ARM_REG_SP)))
    else:
        tail.append((addr, None, None))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for a, lr, sp in list(tail)[-14:]:
    print("  pc=%08X lr=%s sp=%s" % (a, "0x%08X"%lr if lr else "-", "0x%08X"%sp if sp else "-"))
