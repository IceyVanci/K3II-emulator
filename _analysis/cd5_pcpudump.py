
"""per-CPU 结构 0x409F6820 内容 + 谁在写 +8。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("=== 检查点里 per-CPU 结构 0x409F6820 前 0x20 字 ===")
for k in range(8):
    a=0x409F6820+k*4
    print("   [0x%08X] = 0x%08X"%(a,u32(a) or 0))
print("   0x409F6824 = 0x%08X  (已知 ready)"%(u32(0x409F6824) or 0))
print("")
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x409F6820<=address<0x409F6828:
        W[(address,size,value,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("20M 稳态窗口内 per-CPU+0..+7 的写：%d"%sum(W.values()))
for (a,s,v,pcv),n in W.most_common(10):
    print("   0x%08X size=%d val=0x%08X pc=0x%08X x%d"%(a,s,v,pcv,n))
