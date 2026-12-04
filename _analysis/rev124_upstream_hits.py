
"""这些上游函数在启动里跑没跑？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
W=[0x020244C4,0x02025488,0x02025CC8,0x0202182C,0x020248B4,0x0203EC28,0x02040C54,
   0x02021B48,0x0203ED40,0x0205D78C,0x02040420,0x0204B438,0x0204B75C]
c=Cpu(IMG, mode="strict", with_devices=True)
H=collections.Counter()
def onc(uc,address,size,user):
    if address in W: H[address]+=1
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,onc)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
c.mu.hook_del(h)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
hit=[(a,H[a]) for a in W if H[a]]
print("命中的: %s"%([("0x%08X x%d"%(a,n)) for a,n in hit] or "**一个都没有**"))
print("未命中: %d / %d"%(len(W)-len(hit),len(W)))
