
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
last = collections.deque(maxlen=50)
allnums = collections.Counter()
def h(uc, intno, user):
    if intno == 2:
        lr = uc.reg_read(4)  # placeholder
        n = cpu.exc._svc_number(uc.reg_read(11) and uc.reg_read(11))
        last.append((cpu.ins, n))
cpu.mu.hook_add(unicorn.UC_HOOK_INTR, h)
st = cpu.run(max_ins=4000000)
print("svc numbers:", st["exceptions"]["svc_numbers"])
print("last SVC (ins, number):")
for ins, n in list(last)[-30:]:
    print("   %8d  #%s" % (ins, n))
