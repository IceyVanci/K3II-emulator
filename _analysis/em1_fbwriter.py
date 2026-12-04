
"""开机阶段谁在画帧缓冲？统计 0x20A00000 段的写与绘制代码。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20A00000<=address<0x20D00000:
        W[(address>>12, uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+30_000_000)
print("stop=%s 帧缓冲写 %d 次"%(st["stop_reason"],sum(W.values())))
for (pg,pcv),n in W.most_common(12):
    print("   页 0x%05X000 pc=0x%08X x%d"%(pg,pcv,n))
