
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0; N=120
names=[]
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
def onw(uc,access,address,size,value,user):
    off=(address-BASE) % STRIDE
    if 0x1C <= off < 0x24:
        names.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size,
                      value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE,end=BASE+N*STRIDE)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print("对任务名槽（+0x1C..0x23）的写共 %d 次" % len(names))
print("%-10s %-10s %-10s %-4s %s" % ("ins","pc","addr","size","value"))
for t in names[:60]:
    print("%-10d 0x%08X 0x%08X %-4d 0x%08X" % t)
