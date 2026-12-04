
"""稳态下 0x20A00000 帧缓冲还收不收写入？（判断图像通路是否仍在工作）"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x20A00000,0x20B00000
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if LO<=address<HI: W[(address>>12, uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
print("0x20A00000 块写入次数 = %d"%sum(W.values()))
for (pg,pcv),n in W.most_common(10):
    print("   page 0x%08X pc=0x%08X x%d"%(pg<<12,pcv,n))
