
"""从头启动，抓谁在画帧缓冲 0x20A00000（找绘制代码）。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20A00000<=address<0x20D00000:
        W[(address>>12, uc.reg_read(UC_ARM_REG_PC), uc.reg_read(UC_ARM_REG_LR))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("帧缓冲写 %d 次，涉及 %d 页"%(sum(W.values()),len({a for a,_,_ in W})))
for (pg,pcv,lr),n in W.most_common(15):
    print("   页 0x%05X000 pc=0x%08X lr=0x%08X x%d"%(pg,pcv,lr,n))
