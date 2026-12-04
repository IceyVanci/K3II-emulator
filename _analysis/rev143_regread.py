
"""启动过程中，类注册表/类名表区被读过吗？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
H=collections.Counter(); SITE=collections.Counter()
def onr(uc,access,address,size,value,user):
    if 0x020D0300 <= address < 0x020D5000:
        H[(address>>12)<<12]+=1
        try: SITE[uc.reg_read(UC_ARM_REG_PC)]+=1
        except Exception: pass
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
c.mu.hook_del(h)
tot=sum(H.values())
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("0x020D0300-0x020D5000 区被读: %d 次，涉及 %d 个页"%(tot,len(H)))
for k,n in H.most_common(8):
    print("   页 0x%08X  %d 次"%(k,n))
print("")
print("读点 PC（前 10）:", [("0x%08X x%d"%(p,n)) for p,n in SITE.most_common(10)] or "无")
