
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
calls=[]
def on(uc,a,s,u):
    if len(calls)<300:
        calls.append((c.ins, uc.reg_read(UC_ARM_REG_LR), uc.reg_read(UC_ARM_REG_R0),
                      uc.reg_read(UC_ARM_REG_R1)))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x022EC140,end=0x022EC140)
c.run(max_ins=1_200_000)
c.mu.hook_del(h)
print("错误处理函数 0x022EC140 被调用 %d 次（跑到 120 万条）" % len(calls))
print("%-10s %-10s %-10s %s" % ("ins","lr(调用点+4)","r0","r1"))
for t in calls[:40]:
    print("%-10d 0x%08X 0x%08X 0x%08X" % t)
