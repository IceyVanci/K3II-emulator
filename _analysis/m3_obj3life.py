
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
rec=[]
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
def onw(uc,access,address,size,value,user):
    if len(rec)<400:
        rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value if value is not None else -1))
h1=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x409F81E8,end=0x409F82D8)
h2=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x40B2F8F0,end=0x40B2F9A0)
c.run(max_ins=2_000_000)
c.mu.hook_del(h1); c.mu.hook_del(h2)
print("对象 3（表项 + 实体）的写共 %d 次" % len(rec))
print("%-10s %-10s %-10s %-4s %s" % ("ins","pc","addr","size","value"))
for t in rec[:70]:
    print("%-10d 0x%08X 0x%08X %-4d 0x%08X" % t)
