
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def run(timer):
    cpu = Cpu(img, mode="discovery", with_devices=True)
    cpu.timer_enable = timer
    cpu.timer_irq = 27
    cpu.router.log_limit = 100000
    st = cpu.run(max_ins=3000000)
    per = collections.Counter()
    for pc, addr, val, size in cpu.router.log:
        per[addr & ~0xFFF] += 1
    return st, per

a_st, a_per = run(False)
b_st, b_per = run(True)
print("timer OFF: ins=%d stop=%s" % (a_st["instructions"], a_st["stop_reason"]))
print("timer ON : ins=%d stop=%s" % (b_st["instructions"], b_st["stop_reason"]))
print()
print("只在 timer ON 出现的 MMIO 页：")
for page in sorted(set(b_per) - set(a_per)):
    print("   0x%08X  %d 次" % (page, b_per[page]))
print()
print("两次都有但次数差异大的：")
for page in sorted(set(a_per) & set(b_per)):
    if abs(a_per[page] - b_per[page]) > 5:
        print("   0x%08X  off=%d  on=%d" % (page, a_per[page], b_per[page]))
