
"""hdmi 块 0x30018000 在完整启动里被写 68 次、读 1 次——看写了什么。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
W=[]
def onw(uc,access,address,size,value,user):
    if 0x30018000<=address<0x30019000:
        W.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size, value&0xFFFFFFFF))
R=[]
def onr(uc,access,address,size,value,user):
    if 0x30018000<=address<0x30019000:
        R.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, size))
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d  写 %d 次，读 %d 次"%(st["stop_reason"],st["instructions"],len(W),len(R)))
print("")
print("=== 写点（pc, 偏移, 值）===")
cnt=collections.Counter((pc,addr-0x30018000,val) for _,pc,addr,_,val in W)
for (pc,off,val),n in cnt.most_common(30):
    print("   pc=0x%08X  +0x%03X <- 0x%08X  x%d"%(pc,off,val,n))
print("")
print("=== 读点 ===")
for ins,pc,addr,size in R[:6]:
    print("   ins=%-11d pc=0x%08X  +0x%03X size=%d"%(ins,pc,addr-0x30018000,size))
