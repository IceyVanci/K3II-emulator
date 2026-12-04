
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
    rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address-BASE-2*STRIDE, value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE+2*STRIDE,end=BASE+3*STRIDE)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("槽 2（任务id=3）在 11.4 亿条内被写 %d 次，只看关键偏移（0x3B 状态 / 0x40 / 0x14）:" % len(rec))
for ins,pc,off,val in rec:
    if off in (0x3B,0x40,0x41,0x42,0x43,0x14,0x15,0x16,0x17):
        print("   ins=%-12d pc=0x%08X off=+0x%02X val=0x%X" % (ins,pc,off,val))
