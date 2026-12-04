import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
cnt=collections.Counter()
for lo,hi,tag in ((0x02660000,0x0266FFFF,"LVS 0x0266"),(0x02670000,0x0267FFFF,"LVS 0x0267"),(0x02714000,0x02714FFF,"display slot66 code")):
    def mk(t):
        def on(uc,a,s,us): cnt[t]+=1
        return on
    c.mu.hook_add(unicorn.UC_HOOK_CODE,mk(tag),begin=lo,end=hi)
c.run(max_ins=1_140_000_000)
for k,v in cnt.items(): print("%s: %d hits" % (k,v))
print("LVS 0x0266 executed?", cnt.get("LVS 0x0266",0) > 0)
