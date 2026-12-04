
"""稳态下"设备地址"的读写画像（只看 0x10000000-0x3FFFFFFF 与 0xF8000000-0xFFFFFFFF）。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def isdev(a):
    return (0x10000000<=a<0x40000000) or (0xC0000000<=a<0xF0000000) or (0xF8000000<=a<=0xFFFFFFFF)
R=collections.Counter(); W=collections.Counter()
def onr(uc,access,address,size,value,user):
    if isdev(address): R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
def onw(uc,access,address,size,value,user):
    if isdev(address): W[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr); uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+30_000_000)
print("设备读 %d 次 / %d 对；设备写 %d 次 / %d 对"%(sum(R.values()),len(R),sum(W.values()),len(W)))
print("")
print("=== 设备读 top 30 ===")
for (a,pcv),n in R.most_common(30):
    print("   R 0x%08X pc=0x%08X x%d"%(a,pcv,n))
print("")
print("=== 设备写 top 20 ===")
for (a,pcv),n in W.most_common(20):
    print("   W 0x%08X pc=0x%08X x%d"%(a,pcv,n))
