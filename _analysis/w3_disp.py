
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
rec=[]; pcs=collections.Counter()
def onw(uc,access,address,size,value,user):
    pcs[uc.reg_read(UC_ARM_REG_PC)]+=1
    if len(rec)<40: rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x80000000,end=0x80020000)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("对 0x80000000..0x80020000 的写共 %d 次" % sum(pcs.values()))
print("写方 PC 分布（前 10）:")
for p,n in pcs.most_common(10):
    print("   0x%08X  %d 次" % (p,n))
print()
print("前 25 次写:")
for t in rec[:25]:
    print("   ins=%-12d pc=0x%08X addr=0x%08X size=%d val=0x%X" % t)
