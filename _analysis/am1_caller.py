import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x20A00000,0x20D00000
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
calls=collections.Counter(); detail=[]
def on(uc,addr,size,user):
    r0=uc.reg_read(UC_ARM_REG_R0)
    if not (LO<=r0<HI): return
    r1=uc.reg_read(UC_ARM_REG_R1); r2=uc.reg_read(UC_ARM_REG_R2); lr=uc.reg_read(UC_ARM_REG_LR)
    key=(lr, r0>>16, r2)
    calls[key]+=1
    if len(detail)<20: detail.append((c.ins,lr,r0,r1,r2))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x02712898,end=0x02712898)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("memcpy calls with dest in 0x20A00000 block: %d distinct (caller,dest>>16,len)" % len(calls))
for (lr,dp,ln),n in calls.most_common(15):
    print("   caller=0x%08X dest~0x%08X len=%-8d x%d" % (lr, dp<<16, ln if ln is not None else -1, n))
print("samples:")
for t in detail: print("   ins=%d caller=0x%08X dest=0x%08X src=0x%08X len=%d" % t)
