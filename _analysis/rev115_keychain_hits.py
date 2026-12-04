
"""启动全过程里，按键调用链上的这些地址分别命中多少次？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
WATCH=[0x0209C02C,0x0209C720,0x0209C888,0x0209CBFC,
       0x02024338,0x02024F80,0x02025444,0x02026304,0x02077614,
       0x02024308,0x02024F2C,0x020253B8,0x020262F4,0x02077604,0x0207A150]
c=Cpu(IMG, mode="strict", with_devices=True)
H=collections.Counter()
def onc(uc,address,size,user):
    if address in WATCH: H[address]+=1
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,onc)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
c.mu.hook_del(h)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("")
print("按键调用链上的命中：")
for a in WATCH:
    n=H.get(a,0)
    print("   0x%08X  %s"%(a, ("命中 %d 次"%n) if n else "**0 次**"))
