
import sys
sys.path.insert(0,".")
import unicorn.arm_const as AC
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

CANON = []
for n in ["R0","R1","R2","R3","R4","R5","R6","R7","R8","R9","R10","R11","R12",
          "SP","LR","PC","CPSR","SPSR",
          "SP_IRQ","LR_IRQ","SP_SVC","LR_SVC","SP_ABT","LR_ABT","SP_UND","LR_UND",
          "SP_FIQ","LR_FIQ","SP_USR","LR_USR",
          "R8_FIQ","R9_FIQ","R10_FIQ","R11_FIQ","R12_FIQ",
          "FPSCR","FPEXC"]:
    k = "UC_ARM_REG_" + n
    if hasattr(AC,k): CANON.append((n,getattr(AC,k)))
    else: print("missing", n)
for i in range(32):
    k="UC_ARM_REG_D%d"%i
    if hasattr(AC,k): CANON.append((k,getattr(AC,k)))
print("canonical count:", len(CANON))

c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
c.run(max_ins=3_539_094)
regs={}
for n,rid in CANON:
    try: regs[n]=c.mu.reg_read(rid)
    except Exception as e: print("read fail",n,type(e).__name__)
c2=Cpu(img,mode="strict",with_devices=True)
bad=[]
for n,rid in CANON:
    if n not in regs: continue
    try: c2.mu.reg_write(rid, regs[n])
    except Exception as e: bad.append((n,"write",type(e).__name__))
diff=[]
for n,rid in CANON:
    if n not in regs: continue
    try:
        v=c2.mu.reg_read(rid)
        if v!=regs[n]: diff.append((n, hex(regs[n]), hex(v)))
    except Exception as e: diff.append((n,"readerr",type(e).__name__))
print("write failures:", bad)
print("verify diffs:", len(diff), diff[:12])
