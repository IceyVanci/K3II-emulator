
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
last = collections.deque(maxlen=40)
def h(uc, intno, user):
    if intno == 2:
        last.append((cpu.ins, cpu.exc._last_irq))
cpu.mu.hook_add(__import__("unicorn").UC_HOOK_INTR, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("svc numbers:", st["exceptions"]["svc_numbers"])
print("last SVC withdrawals (ins, number):")
for ins, num in list(last):
    print("   %8d  #%s" % (ins, num))
