
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
rec=[]
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
LO,HI=0x404B07C0,0x404B0820
def onw(uc,access,address,size,value,user):
    if len(rec)<200:
        rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
c.run(max_ins=600_000)
c.mu.hook_del(h)
print("EMTsk 等待块 0x%08X..0x%08X 的写共 %d 次（跑到 60 万条）" % (LO,HI,len(rec)))
print("%-10s %-10s %-10s %-4s %s" % ("ins","pc","addr","size","value"))
for t in rec:
    print("%-10d 0x%08X 0x%08X %-4d 0x%08X" % t)
