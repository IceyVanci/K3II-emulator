
"""0x20020000 区块：稳态 + LV 供位两种情况下，各寄存器被谁读/写。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
R=collections.Counter(); Wr=collections.Counter()
def onr(uc,access,address,size,value,user):
    if 0x20020000<=address<0x20021000:
        R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
def onw(uc,access,address,size,value,user):
    if 0x20020000<=address<0x20021000:
        Wr[(address,value,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+10_000_000)
print("=== 稳态 1000 万条：0x20020000 区块访问 ===")
print("读 %d 次，%d 个不同地址"%(sum(R.values()),len({a for a,_ in R})))
for (a,pcv),n in sorted(R.items())[:25]:
    print("   R 0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("")
print("写 %d 次，%d 个不同地址"%(sum(Wr.values()),len({a for a,_,_ in Wr})))
for (a,v,pcv),n in sorted(Wr.items())[:25]:
    print("   W 0x%08X <- 0x%08X pc=0x%08X x%d"%(a,v,pcv,n))
