
"""动态找 0x02545EC8 的调用者（LR），以及调用时的上下文。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_R0
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
HITS=[]
def onc(uc,address,size,user):
    if address in (0x02545EC8,0x02545EE0,0x02545E90):
        HITS.append((c.ins, address, uc.reg_read(UC_ARM_REG_LR), uc.reg_read(UC_ARM_REG_R0)))
uc.hook_add(unicorn.UC_HOOK_CODE,onc)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d  命中 %d 次"%(st["stop_reason"],st["instructions"],len(HITS)))
cnt=collections.Counter((a,lr) for _,a,lr,_ in HITS)
print("=== (入口, LR) 统计 ===")
for (a,lr),n in cnt.most_common(10):
    print("   0x%08X  LR=0x%08X  x%d"%(a,lr,n))
print("")
print("=== 前 8 次详情 ===")
for ins,a,lr,r0 in HITS[:8]:
    print("   ins=%-12d entry=0x%08X LR=0x%08X r0=0x%08X"%(ins,a,lr,r0))
