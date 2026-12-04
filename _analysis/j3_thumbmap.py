
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
pcs=collections.Counter()
def on(uc,a,s,u):
    if uc.reg_read(UC_ARM_REG_CPSR) & 0x20:
        pcs[a & ~0xFFF] += 1
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
c.run(max_ins=20_000_000)
c.mu.hook_del(h)
print("20M 条内 Thumb 执行的 4 KiB 页数: %d，总指令 %d" % (len(pcs), sum(pcs.values())))
print()
print("%-10s %-8s" % ("页","Thumb 指令数"))
for page,n in pcs.most_common(20):
    print("0x%08X  %-8d" % (page,n))
