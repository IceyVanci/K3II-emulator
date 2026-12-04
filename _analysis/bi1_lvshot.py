import sys, collections
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
hot=collections.Counter()
c.mu.hook_add(unicorn.UC_HOOK_CODE,lambda u,a,s,us: hot.__setitem__(a,hot[a]+1),begin=0x02660000,end=0x0266FFFF)
c.run(max_ins=1_140_000_000)
print("LVS hot PCs over full boot:")
for pc,n in hot.most_common(15): print("   0x%08X  x%d" % (pc,n))
