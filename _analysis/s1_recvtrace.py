
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/woken.k3s"), mode="strict", with_devices=True)
uc=c.mu
recv=[]; disp=[]
def on_recv(ucx,a,s,u):
    if len(recv)<8:
        recv.append((c.ins, ucx.reg_read(UC_ARM_REG_R0), ucx.reg_read(UC_ARM_REG_R1),
                     ucx.reg_read(UC_ARM_REG_R2), ucx.reg_read(UC_ARM_REG_R3)))
def on_disp(ucx,a,s,u):
    if len(disp)<8:
        disp.append((c.ins, ucx.reg_read(UC_ARM_REG_R0), ucx.reg_read(UC_ARM_REG_R1),
                     ucx.reg_read(UC_ARM_REG_R2)))
h1=uc.hook_add(unicorn.UC_HOOK_CODE,on_recv,begin=0x022E81F8,end=0x022E81F8)
h2=uc.hook_add(unicorn.UC_HOOK_CODE,on_disp,begin=0x022ECD24,end=0x022ECD24)
c.resume(c.ins+200_000)
uc.hook_del(h1); uc.hook_del(h2)
print("0x022E81F8 被调用（前 8 次）:")
for t in recv:
    print("   ins=%-12d r0=0x%08X r1=0x%08X r2=0x%08X r3=0x%08X" % t)
print()
print("分派器 0x022ECD24 被调用（前 8 次）:")
for t in disp:
    print("   ins=%-12d r0=0x%08X r1=0x%08X r2=0x%08X" % t)
