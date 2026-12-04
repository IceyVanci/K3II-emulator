
"""监视 per-CPU +8（状态字节）在稳态里是否被写。上次范围写错漏掉了 +8。"""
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
    if 0x409F6820<=address<0x409F6830:
        W[(address,size,value,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("稳态 20M：per-CPU +0x00..+0x0F 的写 %d 次"%sum(W.values()))
for (a,s,v,pcv),n in W.most_common(12):
    print("   0x%08X size=%d val=0x%08X pc=0x%08X x%d"%(a,s,v,pcv,n))
print("")
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("当前 [0x409F6828] = 0x%08X"%(u32(0x409F6828) or 0))
