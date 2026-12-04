
"""主序列到底跑没跑？看 0x0202xxxx 区几个函数在完整启动里的命中。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
W=[0x02024308,0x020245E8,0x020255B4,0x020256B0,0x02025DB0,
   0x020244C4,0x02024FC8,0x02025488,0x02025CC8,0x020409CC]
c=Cpu(IMG, mode="strict", with_devices=True)
H=collections.Counter()
def onc(uc,address,size,user):
    if address in W: H[address]+=1
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,onc)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
c.mu.hook_del(h)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
for a in W:
    print("   0x%08X  %s"%(a, ("命中 %d"%H.get(a,0)) if H.get(a) else "**0 次**"))
# 顺便：0x02020000-0x02028000 这段代码整体执行了多少条
print("")
print("（参考）整个 0x02020000-0x02028000 区在启动里的执行次数统计需要额外钩子，此处略")
