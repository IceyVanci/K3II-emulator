
import unicorn, struct
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UcError
from unicorn.arm_const import *
TTBR=0x40000000; SCTLR=0x00C5127F; CODE=0x20000000
def ent(pa,ap,xn,dom,c=1,b=1):
    e=0x2|(pa&0xFFF00000)|((ap&3)<<10)|((dom&0xF)<<5)
    if c:e|=8
    if b:e|=4
    if xn:e|=0x10
    return e
BOOT=[0xE3E00000,0xEE030F10,0xE59F0010,0xEE020F10,0xE59F000C,0xEE010F10,0xE59F0008,0xE1A0F000,TTBR,SCTLR,0]
uc=unicorn.Uc(unicorn.UC_ARCH_ARM,unicorn.UC_MODE_ARM)
for base,size in ((0,0x1000),(0x1000,0x1000),(CODE,0x1000),(0x20080000,0x1000),(TTBR,0x4000)):
    uc.mem_map(base,size)
uc.mem_write(0, (0xE3A00022).to_bytes(4,'little')+(0xEAFFFFFE).to_bytes(4,'little'))     # PA0: r0=0x22
uc.mem_write(0x1000,(0xE3A00033).to_bytes(4,'little')+(0xEAFFFFFE).to_bytes(4,'little'))# PA0x1000: r0=0x33
uc.mem_write(CODE,b''.join(w.to_bytes(4,'little') for w in BOOT))
uc.mem_write(TTBR, ent(0x1000,3,0,0).to_bytes(4,'little'))   # VA0 -> PA 0x1000 (if MMU works)
uc.mem_write(TTBR+0x200*4, ent(CODE,3,0,0).to_bytes(4,'little'))
seq=[];intr=[]
def onc(u,a,s,user):
    seq.append(a)
    if len(seq)>30: u.emu_stop()
def oni(u,i,user):
    intr.append((i,u.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF))
    u.emu_stop()
uc.hook_add(UC_HOOK_CODE,onc); uc.hook_add(UC_HOOK_INTR,oni)
uc.reg_write(UC_ARM_REG_SP,0x20080800)
uc.emu_start(CODE,CODE+0x1C,count=20,timeout=2000000)
print('SCTLR readback=0x%08X' % (uc.reg_read(UC_ARM_REG_C1_C0_2)&0xFFFFFFFF))
uc.emu_start(0x2000001C,0xFFFFFFF0,count=8,timeout=2000000)
print('PC=0x%08X r0=0x%08X (0x22=PA0 code, 0x33=PA0x1000 code => MMU生效)' % (uc.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF, uc.reg_read(UC_ARM_REG_R0)&0xFFFFFFFF))
print('seq=',[hex(a) for a in seq],'intr=',intr)
