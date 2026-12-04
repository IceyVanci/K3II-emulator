
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x40308000,0x4030832C
def watch(c,label,limit):
    seen={}
    def onw(uc,access,address,size,value,user):
        seen.setdefault(address,[]).append((c.ins, uc.reg_read(UC_ARM_REG_PC), value))
    h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
    c.resume(min(c.ins+limit, 10**12))
    c.mu.hook_del(h)
    print("%s: 写过的不同地址 %d 个" % (label, len(seen)))
    for a in sorted(seen):
        first=seen[a][0]
        print("   0x%08X  次数=%-3d 首次 ins=%-12d pc=0x%08X val=0x%X" % (
            a, len(seen[a]), first[0], first[1], first[2] if first[2] is not None else 0))
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=2_000_000)
watch(c,"启动 200 万条",1)
c2,_=S.restore(img, S.read("_checkpoints/woken.k3s"), mode="strict", with_devices=True)
watch(c2,"woken 检查点 100 万条",1_000_000)
