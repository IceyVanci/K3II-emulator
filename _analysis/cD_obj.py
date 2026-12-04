
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

def probe(n, reach=20_000_000):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=reach); c.max_ins=10**15
    box={}
    def on(uc,a,s,u):
        if a==0x026EC4F8 and "obj" not in box: box["obj"]=uc.reg_read(UC_ARM_REG_R0)
    c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(n)
    try: c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC),0,0,400)
    except Exception: pass
    obj=box.get("obj")
    if not obj: return None,None
    def w(a):
        try: return int.from_bytes(c.mu.mem_read(a,4),"little")
        except Exception: return None
    f=[w(obj+k) for k in range(0,0x20,4)]
    return obj,f

for irq in (27, 48, 64, 65, 68, 76, 123, 132, 219):
    obj,f = probe(irq)
    if obj is None: print("irq %3d : 未捕获" % irq); continue
    print("irq %3d obj %08X : %s" % (irq, obj, " ".join(("%08X"%x) if x is not None else "----" for x in f)))
