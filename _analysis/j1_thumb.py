
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
thumb=0; total=0; first=None
def on(uc,a,s,u):
    global thumb, total, first
    total+=1
    if uc.reg_read(UC_ARM_REG_CPSR) & 0x20:
        thumb+=1
        if first is None: first=(c.ins, a)
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print("执行了 %d 条指令，其中处于 Thumb 状态(CPSR.T=1) 的: %d" % (total, thumb))
if first: print("首次出现 Thumb 状态: ins=%d pc=0x%08X" % first)
print()
# 另外看 0x0213A4D8 那 20 次调用的返回值（r0 是否被使用）
c2=Cpu(img,mode="strict",with_devices=True); c2.timer_enable=True
after=[]
def on2(uc,a,s,u):
    if len(after)<20:
        after.append((c2.ins, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_LR)))
h2=c2.mu.hook_add(unicorn.UC_HOOK_CODE,on2,begin=0x022E7F7C,end=0x022E7F7C)
c2.run(max_ins=2_000_000)
c2.mu.hook_del(h2)
print("0x022E7F7C 被调用 %d 次，进入时 r0=" % len(after), [hex(x[1]) for x in after[:8]])
