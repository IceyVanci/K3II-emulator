
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=195_730)
print("起点 ins=%d PC=0x%08X r0=0x%08X r1=0x%08X" % (
    c.ins, c.mu.reg_read(UC_ARM_REG_PC), c.mu.reg_read(UC_ARM_REG_R0), c.mu.reg_read(UC_ARM_REG_R1)))
trace=[]
def on(uc,a,s,u):
    if len(trace)<400:
        trace.append((c.ins,a))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
c.resume(195_860)
c.mu.hook_del(h)
print("终点 ins=%d PC=0x%08X stop=%s" % (c.ins, c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason))
print()
for i,(ins,pc) in enumerate(trace):
    print("  %-8d 0x%08X" % (ins,pc))
