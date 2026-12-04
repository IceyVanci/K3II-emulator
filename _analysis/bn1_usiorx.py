
"""全启动窗口：usio（0x30080000）到底有没有被"读"过？读点是谁？"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x30080000,0x30081000
R=collections.Counter()
def onr(uc,access,address,size,value,user):
    if LO<=address<HI:
        R[(address,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s ticks=%d"%(st["instructions"],st["stop_reason"],st["timer_ticks"]))
print("usio 读点：%d 个不同 (addr,pc)，总次数 %d"%(len(R),sum(R.values())))
for (a,pcv),n in R.most_common(20):
    ch=((a-LO)>>4)+1
    print("   addr=0x%08X ch=%d off=0x%02X  pc=0x%08X  x%d"%(a,ch,(a-LO)&0xF,pcv,n))
