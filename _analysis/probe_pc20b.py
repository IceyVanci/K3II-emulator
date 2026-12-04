
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.irq_period, cpu.irq_number, cpu.irq_start = 100000, 5, 1000000
tail = collections.deque(maxlen=400)
def h(uc, addr, size, user):
    g = lambda n: uc.reg_read(getattr(A, "UC_ARM_REG_"+n))
    tail.append((addr, g("CPSR"), g("LR"), g("IP")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=2500000)
print("ins=%d stop=%s wfi=%d taken=%d" % (st["instructions"], st["stop_reason"], st["wfi"], st["irq"]["taken"]))
rows = list(tail)
# find the wfi index
idx = None
for i in range(len(rows)-1, -1, -1):
    if rows[i][0] == 0x022EC460:
        idx = i; break
print("wfi at tail index", idx, "of", len(rows))
start = max(0, (idx if idx is not None else len(rows)) - 6)
for addr, cpsr, lr, ip in rows[start:start+45]:
    print("  pc=%08X cpsr=%08X mode=%02X I=%d lr=%08X ip=%08X"
          % (addr, cpsr, cpsr & 0x1F, (cpsr>>7)&1, lr, ip))
