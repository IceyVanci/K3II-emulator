
"""rev65：启动过程中，成像块 0x20000000-0x2002FFFF 里哪些寄存器被「反复读」（轮询特征）？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
RD=collections.Counter(); SITE=collections.Counter()
def onr(uc,access,address,size,value,user):
    if 0x20000000<=address<0x20030000:
        a=address & ~3
        RD[a]+=1
        try: SITE[(a,uc.reg_read(UC_ARM_REG_PC))]+=1
        except Exception: pass
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
c.timer_enable=True; c._stop_reason=""
try: st=c.run(max_ins=1_200_000_000); stop=st["stop_reason"]
except Exception as e: stop="err:"+repr(e)[:60]
print("stop=%s ins=%d"%(stop,c.ins))
print("成像块被读的不同地址: %d，总读次数: %d"%(len(RD),sum(RD.values())))
print("=== 读次数最多的 25 个 ===")
for a,n in RD.most_common(25):
    sites=[(pc,k) for (aa,pc),k in SITE.items() if aa==a]
    top=", ".join("pc=0x%08X x%d"%(pc,k) for pc,k in sorted(sites,key=lambda x:-x[1])[:3])
    print("   0x%08X 读 %5d 次   %s"%(a,n,top))
print("")
print("=== 读 >20 次的地址（疑似轮询点）===")
hot=[(a,n) for a,n in RD.items() if n>20]
print("   共 %d 个"%len(hot))
for a,n in sorted(hot,key=lambda x:-x[1])[:15]:
    print("   0x%08X x%d"%(a,n))
