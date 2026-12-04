
"""稳态下所有外设读的完整画像：找周期性轮询（按键扫描最可能是这种）。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
R=collections.Counter(); W=collections.Counter()
def onr(uc,access,address,size,value,user):
    R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
def onw(uc,access,address,size,value,user):
    W[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+30_000_000)
print("stop=%s"%st["stop_reason"])
print("外设读 %d 次 / %d 个(地址,pc)对；写 %d 次 / %d 对"%(sum(R.values()),len(R),sum(W.values()),len(W)))
print("")
print("=== 读次数最多的 25 个 ===")
for (a,pcv),n in R.most_common(25):
    print("   R 0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("")
print("=== 按设备页汇总 ===")
pg=collections.Counter()
for (a,pcv),n in R.items(): pg[a>>12]+=n
for p_,n in pg.most_common(12):
    print("   0x%05X000  %d"%(p_,n))
