
"""抓开机那次 memcpy 的源/目的/长度（谁把图塞进帧缓冲的）。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_PC,UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
C=collections.Counter()
def p(uc,address,size,user):
    if address==0x02712898:
        C[(uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1),uc.reg_read(UC_ARM_REG_R2),uc.reg_read(UC_ARM_REG_LR))]+=1
uc.hook_add(unicorn.UC_HOOK_CODE,p)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("memcpy 调用 %d 次（去重 %d）"%(sum(C.values()),len(C)))
for (r0,r1,r2,lr),n in C.most_common(12):
    tag=""
    if r0 and 0x20A00000<=r0<0x20D00000: tag=" [目标=帧缓冲]"
    print("   dst=0x%08X src=0x%08X len=0x%X lr=0x%08X x%d%s"%(r0,r1,r2,lr,n,tag))
