import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
cnt=collections.Counter()
for lo,hi,tag in ((0x02430000,0x0247FFFF,"UI framework 0x0243-0x0247"),(0x0247C000,0x0247E000,"SwitchTest/Icon 0x0247C")):
    def mk(t):
        def on(uc,a,s,us): cnt[t]+=1
        return on
    c.mu.hook_add(unicorn.UC_HOOK_CODE,mk(tag),begin=lo,end=hi)
c.run(max_ins=1_140_000_000)
for k,v in cnt.items(): print("%s : %d hits over full boot" % (k,v))
