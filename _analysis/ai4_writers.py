import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x20A00000,0x20D00000
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
per=collections.defaultdict(lambda: {"n":0,"lo":None,"hi":None,"vals":collections.Counter(),"sizes":collections.Counter()})
def onw(uc,access,address,size,value,user):
    pc=uc.reg_read(UC_ARM_REG_PC)
    d=per[pc]
    d["n"]+=1; d["sizes"][size]+=1; d["vals"][value]+=1
    if d["lo"] is None or address<d["lo"]: d["lo"]=address
    if d["hi"] is None or address>d["hi"]: d["hi"]=address
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("writers to 0x20A00000 block: %d" % len(per))
for pc,d in sorted(per.items(), key=lambda kv:-kv[1]["n"]):
    vs=d["vals"].most_common(4)
    print("  pc=0x%08X n=%-6d addr 0x%08X..0x%08X sizes=%s vals=%s" % (
        pc,d["n"],d["lo"],d["hi"],dict(d["sizes"]),[(hex(v),c2) for v,c2 in vs]))
