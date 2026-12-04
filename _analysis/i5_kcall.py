
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from capstone import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x0213A4D8 ===")
for i in md.disasm(img[0x0213A4D8-BASE:0x0213A4D8-BASE+0x50], 0x0213A4D8):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
print()
print("=== 0x022E7C0C ===")
for i in md.disasm(img[0x022E7C0C-BASE:0x022E7C0C-BASE+0x60], 0x022E7C0C):
    print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
calls=[]
def on(uc,a,s,u):
    if len(calls)<200:
        calls.append((c.ins, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1),
                      uc.reg_read(UC_ARM_REG_R2), uc.reg_read(UC_ARM_REG_R3),
                      uc.reg_read(UC_ARM_REG_LR)))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x0213A4D8,end=0x0213A4D8)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print()
print("0x0213A4D8 被调用 %d 次（跑到 200 万条）" % len(calls))
print("%-10s %-10s %-10s %-10s %-10s %-10s" % ("ins","r0","r1","r2","r3","lr"))
for t in calls[:40]:
    print("%-10d %08X   %08X   %08X   %08X   %08X" % t)
