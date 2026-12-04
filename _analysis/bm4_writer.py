
"""谁写 0x4041E87C（显示提交的"对象 ID"，当前是 -1）？"""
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
LO,HI=0x4041E800,0x4041E900
log=[]
def onw(uc,access,address,size,value,user):
    if LO<=address<HI:
        log.append((address,size,value,uc.reg_read(UC_ARM_REG_PC),c.ins))
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
st=c.run(max_ins=4_000_000)
print("stop=%s ins=%d  写次数=%d"%(st["stop_reason"],st["instructions"],len(log)))
for a,s,v,pcv,ins in log[:40]:
    print("   ins=%-10d 0x%08X size=%d val=0x%08X pc=0x%08X"%(ins,a,s,v,pcv))
print("")
print("=== 结构体 0x4041E878 附近（跑完后）===")
for off in range(-0x20,0x28,4):
    a=0x4041E878+off
    print("   [0x%08X] = 0x%08X"%(a,rd(a) or 0))
