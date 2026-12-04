import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
cnt=collections.Counter()
def mk(t):
    def on(uc,a,s,us): cnt[t]+=1
    return on
c.mu.hook_add(unicorn.UC_HOOK_CODE,mk("UI 0x0243-0x0247"),begin=0x02430000,end=0x0247FFFF)
c.mu.hook_add(unicorn.UC_HOOK_CODE,mk("SwitchTest 0x0247C"),begin=0x0247C000,end=0x0247E000)
c.mu.hook_add(unicorn.UC_HOOK_CODE,mk("menu str region 0x02835"),begin=0x02835000,end=0x02839000)
c.run(max_ins=1_140_000_000)
print("UI 0x0243-0x0247 hits: %d" % cnt.get("UI 0x0243-0x0247",0))
print("SwitchTest 0x0247C hits: %d" % cnt.get("SwitchTest 0x0247C",0))
print("menu string region hits: %d" % cnt.get("menu str region 0x02835",0))
