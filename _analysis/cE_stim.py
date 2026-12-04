
import sys, json
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

IRQS=[27,29,48,64,65,66,68,69,76,77,79,80,81,83,84,85,86,87,88,89,90,92,93,94,96,99,
104,105,106,107,123,128,132,136,138,139,141,143,144,148,159,160,161,162,176,187,
194,195,196,197,198,199,201,206,208,209,211,219]

DISP_LO, DISP_HI = 0x02660000, 0x02680000
DISP_ENTRY = 0x026C2550

out=[]
for irq in IRQS:
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    c.run(max_ins=20_000_000)
    c.max_ins=10**15
    pcs=[]
    def on(uc,a,s,u):
        if len(pcs)<4000: pcs.append(a)
    h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
    c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
    c.raise_irq(irq)
    try: c.mu.emu_start(c.mu.reg_read(UC_ARM_REG_PC),0,0,3000)
    except Exception: pass
    c.mu.hook_del(h)
    disphit=[p for p in pcs if DISP_LO<=p<DISP_HI]
    rec={"irq":irq,"n":len(pcs),"disp":len(disphit),
         "entry":DISP_ENTRY in pcs,
         "first":["%08X"%p for p in pcs[:6]]}
    out.append(rec)
    print("irq %3d  n=%-5d disp=%-4d entry=%s  %s" % (
        irq, rec["n"], rec["disp"], rec["entry"], " ".join(rec["first"])), flush=True)
json.dump(out, open("_analysis/_irqstim.json","w"))
print("DONE")
