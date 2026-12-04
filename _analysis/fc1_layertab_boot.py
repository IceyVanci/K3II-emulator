
"""从头启动：层描述表 0x404A7900 在整个开机过程中有没有被登记？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x404A7900<=address<0x404A7980:
        W[(address,value,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("层描述表写：%d 次"%sum(W.values()))
for (a,v,pcv),n in sorted(W.items())[:20]:
    print("   0x%08X <- 0x%08X pc=0x%08X x%d"%(a,v,pcv,n))
if not W: print("   （整个开机过程中层表从未被写 —— 没有任何图层被登记）")
