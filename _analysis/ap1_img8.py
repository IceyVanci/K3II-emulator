import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
TGT=0xC6000008
vals=[]
def onw(uc,access,address,size,value,user):
    if len(vals)<500: vals.append((c.ins, uc.reg_read(UC_ARM_REG_PC), value))
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=TGT,end=TGT+4)
c.run(max_ins=1_140_000_000)
print("writes to imgproc0+0x8: %d" % len(vals))
print("first 30:")
for ins,pc,v in vals[:30]: print("   ins=%-12d pc=0x%08X val=0x%08X" % (ins,pc,v))
print("last 10:")
for ins,pc,v in vals[-10:]: print("   ins=%-12d pc=0x%08X val=0x%08X" % (ins,pc,v))
vs=[v for _,_,v in vals]
uniq=sorted(set(vs))
print("distinct values: %d" % len(uniq))
print("range: 0x%08X .. 0x%08X" % (min(uniq),max(uniq)) if uniq else "none")
if len(uniq)<40: print("all distinct values: %s" % [hex(x) for x in uniq])
diffs=[uniq[i+1]-uniq[i] for i in range(len(uniq)-1)] if len(uniq)>1 else []
if diffs: print("distinct-value deltas: %s" % [hex(d) for d in sorted(set(diffs))][:12])
