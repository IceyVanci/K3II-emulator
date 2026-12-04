
import sys, struct
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
lit=struct.pack("<I",0x40308020)
refs=[]; i=IMG.find(lit)
while i>=0 and len(refs)<40:
    refs.append(BASE+i); i=IMG.find(lit,i+1)
print("字面量 0x40308020 在镜像里出现 %d 次: %s" % (len(refs), [hex(x) for x in refs]))
print()
def watch(c,label,limit):
    rec=[]
    def onw(uc,access,address,size,value,user):
        if len(rec)<40:
            rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), value if value is not None else -1))
    h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x40308020,end=0x40308024)
    c.resume(min(c.ins+limit, 1_160_000_000+limit))
    c.mu.hook_del(h)
    print("%s: 写 0x40308020 共 %d 次" % (label, len(rec)))
    for t in rec[:20]:
        print("    ins=%-12d pc=0x%08X val=0x%08X" % t)
c=Cpu(IMG,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=2_000_000)
watch(c,"启动 200 万条",1)
c2,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
watch(c2,"检查点后 100 万条",1_000_000)
