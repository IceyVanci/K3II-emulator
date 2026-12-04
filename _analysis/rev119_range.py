
"""0x02020000-0x02028000 整段在启动里执行了多少条？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
H=collections.Counter()
def onc(uc,address,size,user):
    if 0x02020000 <= address < 0x02028000:
        H[address]+=1
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,onc)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
c.mu.hook_del(h)
tot=sum(H.values())
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("0x02020000-0x02028000 区执行指令数: %d，不同 PC %d 个"%(tot,len(H)))
if H:
    print("命中最多的 10 个:", [(("0x%08X"%a),n) for a,n in H.most_common(10)])
else:
    print("=> 该区**完全未执行**")
