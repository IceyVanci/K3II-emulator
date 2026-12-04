
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0; N=120
ent={}; stk={}
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
def onw(uc,access,address,size,value,user):
    off=(address-BASE) % STRIDE
    n=(address-BASE)//STRIDE
    if 0x24<=off<0x28:
        ent.setdefault(n,[]).append((c.ins, uc.reg_read(UC_ARM_REG_PC), value))
    elif 0x30<=off<0x34:
        stk.setdefault(n,[]).append((c.ins, uc.reg_read(UC_ARM_REG_PC), value))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE,end=BASE+N*STRIDE)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print("被写过入口字段(+0x24)的槽位数: %d" % len(ent))
print("被写过栈大小(+0x30)的槽位数: %d" % len(stk))
print()
print("%-4s %-14s %-12s %-14s %s" % ("n","入口写入次数","入口值","栈写入次数","栈值"))
for n in sorted(set(ent)|set(stk)):
    e=ent.get(n,[]); s=stk.get(n,[])
    ev=("0x%08X"%e[-1][2]) if e else "-"
    sv=("0x%X"%s[-1][2]) if s else "-"
    print("%-4d %-14d %-12s %-14d %s" % (n, len(e), ev, len(s), sv))
