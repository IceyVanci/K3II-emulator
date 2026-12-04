
"""稳态下 0x30013000 块（被读 892 次）到底是谁在动？读到了什么？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x30013000,0x30014000
R=collections.Counter(); W=collections.Counter(); RV=collections.Counter(); WV=collections.Counter()
def onr(uc,access,address,size,value,user):
    if LO<=address<HI:
        R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
        RV[(address,value)]+=1
def onw(uc,access,address,size,value,user):
    if LO<=address<HI:
        W[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
        WV[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("stop=%s"%st["stop_reason"])
print("=== 读 (addr,pc) ===")
for (a,pcv),n in R.most_common(10): print("   0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("=== 读到的值分布 ===")
for (a,v),n in RV.most_common(10): print("   0x%08X = 0x%08X x%d"%(a,v,n))
print("=== 写 (addr,pc) ===")
for (a,pcv),n in W.most_common(10): print("   0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("=== 写入值分布 ===")
for (a,v),n in WV.most_common(10): print("   0x%08X <- 0x%08X x%d"%(a,v,n))
