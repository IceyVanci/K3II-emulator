
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=1_000_000

def mk():
    c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
    c.timer_enable=True
    c.run(max_ins=CHECK)
    return c

base=mk(); sna=S.save(base)
print("base TPIDRPRW=0x%08X R4=0x%08X" % (sna.regs.get("TPIDRPRW",-1), sna.regs["R4"]))
print("%-4s %-10s %-10s %-10s %-10s %-10s %-10s" % ("k","a.PC","b.PC","a.R4","b.R4","a.TPIDR","b.TPIDR"))
for k in range(44, 53):
    a=mk(); a.resume(CHECK+k)
    b,_=S.restore(img,sna,mode="strict",with_devices=True); b.resume(CHECK+k)
    apc=a.mu.reg_read(UC_ARM_REG_PC); bpc=b.mu.reg_read(UC_ARM_REG_PC)
    ar4=a.mu.reg_read(UC_ARM_REG_R4); br4=b.mu.reg_read(UC_ARM_REG_R4)
    at=S.read_tpidrprw(a); bt=S.read_tpidrprw(b)
    flag = "" if (apc==bpc and ar4==br4 and at==bt) else "  <<<"
    print("%-4d %08X   %08X   %08X   %08X   %08X   %08X%s" % (k,apc,bpc,ar4,br4,at,bt,flag))
