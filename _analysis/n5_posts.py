
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
IRQS=[27,29,48,64,65,66,68,69,76,77,79,80,81,83,84,85,86,87,88,89,90,92,93,94,96,99,
104,105,106,107,123,128,132,136,138,139,141,143,144,148,159,160,161,162,176,187,
194,195,196,197,198,199,201,206,208,209,211,219]
# EMTsk 的事件队列（16 个 500 字节槽）+ 对象 3 表项
QB_LO,QB_HI=0x404B0800,0x404B2700
OB=0x409F81E8
print("%-5s %-8s %s" % ("irq","队列写","对象3表项写(前3个)"))
hits_total=0
for irq in IRQS:
    c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
    q=[]; o=[]
    def onw(uc,access,address,size,value,user):
        if QB_LO<=address<QB_HI:
            if len(q)<5: q.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address))
        elif OB<=address<OB+0x100:
            if len(o)<3: o.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, value))
    h1=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=QB_LO,end=QB_HI)
    h2=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=OB,end=OB+0x100)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(irq)
    for _ in range(2):
        c.resume(min(c.ins+200_000, 1_140_400_000))
        if c._stop_reason != "max-instructions": break
    c.mu.hook_del(h1); c.mu.hook_del(h2)
    if q or o: hits_total+=1
    print("%-5d %-8d %s" % (irq, len(q), ("; ".join("pc=0x%08X@0x%08X"%(x[1],x[2]) for x in o)) if o else "-"), flush=True)
print()
print("有写队列或对象 3 的中断数:", hits_total, "/", len(IRQS))
