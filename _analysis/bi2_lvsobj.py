import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== 0x026628C0..0x02662940 ===")
for i in md.disasm(IMG[0x026628C0-BASE:0x026628C0-BASE+0x80], 0x026628C0):
    print("%08X: %-8s %s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str))
print("")
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
seen=[]
def on(uc,a,s,us):
    if len(seen)<10: seen.append((c.ins, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R4), uc.reg_read(UC_ARM_REG_LR)))
c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x026628C4,end=0x026628C4)
c.run(max_ins=1_140_000_000)
print("hits at 0x026628C4: %d" % len(seen))
for ins,r0,r4,lr in seen: print("   ins=%d r0=0x%08X r4=0x%08X lr=0x%08X" % (ins,r0,r4,lr))
