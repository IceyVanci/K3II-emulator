
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x20D40000,0x20D60000
log=[]
def onrd(uc,access,address,size,value,user):
    if LO<=address<HI: log.append(("R",address,size,None,uc.reg_read(UC_ARM_REG_PC)))
def onwr(uc,access,address,size,value,user):
    if LO<=address<HI: log.append(("W",address,size,value,uc.reg_read(UC_ARM_REG_PC)))
c.mu.hook_add(unicorn.UC_HOOK_MEM_READ, onrd)
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, onwr)
c.timer_enable=False
st=c.run(max_ins=4_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("0x20D40000-0x20D60000 访问次数: %d"%len(log))
agg=collections.Counter((k,a>>12) for k,a,s,v,p in log)
for (k,pg),n in sorted(agg.items()):
    names=set()
    pcs=set()
    for kk,a,s,v,p in log:
        if kk==k and (a>>12)==pg:
            names.add(a); pcs.add(p)
    print("  %s page 0x%08X : %d 次, %d 个不同偏移, PCs=%s"%(k,pg<<12,n,len(names),", ".join("0x%08X"%p for p in list(pcs)[:6])))
print("")
print("前 30 条：")
for k,a,s,v,p in log[:30]:
    print("   %s addr=0x%08X size=%d val=%s pc=0x%08X"%(k,a,s,v if v is None else "0x%X"%v,p))
