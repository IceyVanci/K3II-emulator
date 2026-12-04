
"""谁在写 0x20800610（显示提交的"对象 ID/请求字"来源）？"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
print("复位时 0x20800610 = 0x%08X"%(rd(0x20800610) or 0))
log=[]
def onw(uc,access,address,size,value,user):
    if 0x20800600<=address<0x20800640:
        log.append((address,size,value,uc.reg_read(UC_ARM_REG_PC),c.ins))
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
st=c.run(max_ins=4_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("0x20800600-0x2080063F 的写：%d 次"%len(log))
for a,s,v,pcv,ins in log[:30]:
    print("   ins=%-10d 0x%08X size=%d val=0x%08X pc=0x%08X"%(ins,a,s,v,pcv))
print("")
print("跑完 0x20800610 = 0x%08X"%(rd(0x20800610) or 0))
