
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0; N=120
rec=[]
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
def onw(uc,access,address,size,value,user):
    off=(address-BASE) % STRIDE
    if 0x3F<=off<0x40:
        rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE+0x3F,end=BASE+(N-1)*STRIDE+0x40)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print("启动阶段对 任务事件字节(T+0x3F) 的写共 %d 次" % len(rec))
print("%-10s %-10s %-10s %s" % ("ins","pc","addr","value"))
for t in rec[:60]:
    print("%-10d 0x%08X 0x%08X 0x%08X" % t)
