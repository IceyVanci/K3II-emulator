import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
TGT=0x40A027E8+0x1C
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
rec=[]
def onw(uc,access,address,size,value,user):
    if len(rec)<60: rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), value if value is not None else -1))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=TGT,end=TGT+4)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("writes to 0x%08X during boot: %d" % (TGT,len(rec)))
for ins,pc,val in rec:
    print("   ins=%-12d pc=0x%08X val=0x%08X" % (ins,pc,val))
print("")
print("final value: 0x%08X" % int.from_bytes(bytes(c.mu.mem_read(TGT,4)),"little"))
