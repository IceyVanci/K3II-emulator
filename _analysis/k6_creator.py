
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
calls=[]
def on(uc,a,s,u):
    if len(calls)<200:
        calls.append((c.ins, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1),
                      uc.reg_read(UC_ARM_REG_R2), uc.reg_read(UC_ARM_REG_R3),
                      uc.reg_read(UC_ARM_REG_LR)))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x021369D0,end=0x021369D0)
sites={}
def on2(uc,a,s,u):
    sites[a]=sites.get(a,0)+1
h2=c.mu.hook_add(unicorn.UC_HOOK_CODE,on2,begin=0x0212829C,end=0x0214EDAC)
c.run(max_ins=2_000_000)
c.mu.hook_del(h); c.mu.hook_del(h2)
print("对象创建函数 0x021369D0 被调用 %d 次" % len(calls))
print("%-10s %-10s %-10s %-10s %-10s %-10s" % ("ins","r0","r1","r2","r3","lr"))
for t in calls:
    print("%-10d 0x%08X 0x%08X 0x%08X 0x%08X 0x%08X" % t)
print()
print("三个候选调用点里被执行过的（命中 0x0212829C / 0x0214C354 / 0x0214EDAC 区间）:")
for a in (0x0212829C,0x0214C354,0x0214EDAC,0x02614824):
    print("   0x%08X: %d 次" % (a, sites.get(a,0)))
