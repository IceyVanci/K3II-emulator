
"""分析 SRIC 块 0x30070000 的访问模式——它是按键目标的候选。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
A=[]
def rec(kind):
    def f(uc_,access,address,size,value,user):
        if 0x30070000<=address<0x30071000:
            try: v=int.from_bytes(bytes(uc_.mem_read(address,size)),"little")
            except Exception: v=-1
            A.append((c.ins,kind,uc_.reg_read(UC_ARM_REG_PC),address-0x30070000,size,v))
    return f
uc.hook_add(unicorn.UC_HOOK_MEM_READ,rec("R"))
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,rec("W"))
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d  事件 %d 条"%(st["stop_reason"],st["instructions"],len(A)))
print("")
print("=== 全部事件（按顺序，最多 40 条）===")
for ins,k,pc,off,size,v in A[:40]:
    print("   ins=%-11d %s pc=0x%08X  +0x%03X size=%d val=0x%08X"%(ins,k,pc,off,size,v&0xFFFFFFFF))
print("")
cnt=collections.Counter((k,off,size) for _,k,_,off,size,_ in A)
print("=== 按(方向,偏移,宽度)统计 ===")
for (k,off,size),n in cnt.most_common(20):
    print("   %s +0x%03X size=%d  x%d"%(k,off,size,n))
