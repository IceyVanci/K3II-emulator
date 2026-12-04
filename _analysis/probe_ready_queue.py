
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
stats = collections.Counter()
nz = []
def h(uc, addr, size, user):
    if cpu.ins % 100000 != 0:
        return
    try:
        cur = int.from_bytes(bytes(uc.mem_read(0x409F6820, 4)), "little")
        head = int.from_bytes(bytes(uc.mem_read(0x409F6824, 4)), "little")
    except Exception:
        return
    stats[(cur == 0, head == 0)] += 1
    if head != 0 and len(nz) < 10:
        nz.append((cpu.ins, cur, head))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h)
st = cpu.run(max_ins=20000000)
print("ins=%d stop=%s ticks=%d taken=%d" % (st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"]))
print("采样统计 (current==0, ready_head==0): ", dict(stats))
print("非空就绪队列样本:", [("ins=%d cur=0x%08X head=0x%08X" % t) for t in nz])
