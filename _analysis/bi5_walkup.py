import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
TARGETS=[0x02665850,0x0266C428,0x02665A0C,0x02667920,0x0266B648,0x02670490,0x026796C0,0x026657FC]
cnt=collections.Counter()
for t in TARGETS:
    def mk(tt):
        def on(uc,a,s,us): cnt[tt]+=1
        return on
    c.mu.hook_add(unicorn.UC_HOOK_CODE,mk(t),begin=t,end=t)
c.run(max_ins=1_140_000_000)
print("execution counts over full boot 11.4e8:")
for t in TARGETS:
    print("   0x%08X  %d" % (t,cnt.get(t,0)))
