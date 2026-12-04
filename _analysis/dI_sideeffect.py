
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=1_000_000)

CORE=["R0","R1","R2","R3","R4","R5","R6","R7","R8","R9","R10","R11","R12","SP","LR","PC"]
def snap_core():
    d={n:c.mu.reg_read(S._reg_id(n)) for n in CORE}
    d["CPSR"]=c.mu.reg_read(UC_ARM_REG_CPSR)
    return d

before=snap_core()
regs=S.save_regs(c.mu)
after=snap_core()
diff={k:(before[k],after[k]) for k in before if before[k]!=after[k]}
print("save_regs 的副作用:", {k:(hex(x),hex(y)) for k,(x,y) in diff.items()} or "无")

# 再测 load_regs
before2=snap_core()
S.load_regs(c.mu, regs)
after2=snap_core()
diff2={k:(before2[k],after2[k]) for k in before2 if before2[k]!=after2[k]}
print("load_regs(原值) 的副作用:", {k:(hex(x),hex(y)) for k,(x,y) in diff2.items()} or "无")

# 再测：save_regs 之后能否继续正常跑
pc0=c.mu.reg_read(UC_ARM_REG_PC)
c.resume(1_000_050)
print("save+load 之后继续 50 条: ins=%d pc %08X -> %08X" % (c.ins, pc0, c.mu.reg_read(UC_ARM_REG_PC)))
