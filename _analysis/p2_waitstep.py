
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=195_000)
print("跑到 ins=%d PC=0x%08X" % (c.ins, c.mu.reg_read(UC_ARM_REG_PC)))
rec=[]
def onw(uc,access,address,size,value,user):
    if len(rec)<200:
        rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x40000000,end=0x42000000)
c.run(max_ins=6_000)
c.mu.hook_del(h)
print("ins=%d  PC=0x%08X  stop=%s" % (c.ins, c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason))
print()
print("这 6000 条里对 DRAM 的写共 %d 次（%d 条指令前 200 次）:" % (len(rec),6_000))
print("%-10s %-10s %-10s %-4s %s" % ("ins","pc","addr","size","value"))
for t in rec[:120]:
    print("%-10d 0x%08X 0x%08X %-4d 0x%08X" % t)
