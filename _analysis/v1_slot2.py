
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
rec=[]
def onw(uc,access,address,size,value,user):
    if len(rec)<200:
        rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value if value is not None else -1))
# 监视槽 2（任务 id=3）的整个 TCB
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE+2*STRIDE,end=BASE+3*STRIDE)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print("槽 2（任务 id=3）TCB 在启动过程中的写共 %d 次（前 80）:" % len(rec))
print("%-12s %-10s %-10s %-4s %s" % ("ins","pc","addr","size","value"))
for t in rec[:80]:
    print("%-12d 0x%08X 0x%08X %-4d 0x%08X" % t)
