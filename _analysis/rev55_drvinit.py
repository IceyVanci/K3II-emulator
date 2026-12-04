
"""rev55：启动过程中谁写显示驱动全局 0x4041E878？"""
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
    W[(uc.reg_read(UC_ARM_REG_PC),address,value&0xFFFFFFFF)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x4041E800,end=0x4041E900)
c.timer_enable=True; c._stop_reason=""
try: st=c.run(max_ins=1_200_000_000); stop=st["stop_reason"]
except Exception as e: stop="err:"+repr(e)[:80]
print("stop=%s ins=%d"%(stop,c.ins))
print("对 0x4041E800-0x4041E900 的写：%d 次，%d 个不同(点,值)"%(sum(W.values()),len(W)))
for (pc,a,v),n in W.most_common(20):
    print("   pc=0x%08X  write 0x%08X <- 0x%08X  x%d"%(pc,a,v,n))
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("结束时 0x4041E878+0=0x%08X +4=0x%08X +8=0x%08X +C=0x%08X"%(
    u32(0x4041E878) or 0,u32(0x4041E87C) or 0,u32(0x4041E880) or 0,u32(0x4041E884) or 0))
