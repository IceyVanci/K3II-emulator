
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
seen = collections.Counter()
def hook(uc, addr, size, user):
    if addr == 0x022EC2B4:      # cmp lr, #0  -> lr 已解析为目标
        seen[uc.reg_read(A.UC_ARM_REG_LR)] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=0x022EC2B4, end=0x022EC2B4)
st = cpu.run(entry=0x02000200, max_ins=1200000)
print("ins", st["instructions"], "svc", st["exceptions"]["svc_numbers"])
for h, n in seen.most_common():
    print("  handler=%08X n=%d" % (h, n))
