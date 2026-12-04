
"""0xD0002020 被读写各 7000+ 次——谁在轮询它？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
R=collections.Counter(); W=collections.Counter(); WV=collections.Counter()
def onr(uc,access,address,size,value,user):
    if 0xD0002000<=address<0xD0002100: R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
def onw(uc,access,address,size,value,user):
    if 0xD0002000<=address<0xD0002100:
        W[(address,uc.reg_read(UC_ARM_REG_PC))]+=1; WV[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("stop=%s"%st["stop_reason"])
print("=== 读点 ===")
for (a,pcv),n in R.most_common(12): print("   addr=0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("=== 写点 ===")
for (a,pcv),n in W.most_common(12): print("   addr=0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("=== 写入值分布 ===")
for (a,v),n in WV.most_common(12): print("   addr=0x%08X val=0x%08X x%d"%(a,v,n))
