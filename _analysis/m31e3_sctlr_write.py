
import unicorn, struct
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
CODE=0x20000000; TTBR=0x40000000; SCTLR=0x00C5127F; OUT=0x20080000
def mrc(crn,rt,opc1=0,opc2=0,crm=0):
    return 0xEE100F10 | (opc1<<21) | (crn<<16) | (rt<<12) | (opc2<<5) | crm
def mcr(crn,rt,opc1=0,opc2=0,crm=0):
    return 0xEE000F10 | (opc1<<21) | (crn<<16) | (rt<<12) | (opc2<<5) | crm
def ent(pa,ap,xn,dom):
    e=0x2|(pa&0xFFF00000)|((ap&3)<<10)|((dom&0xF)<<5)|0xC
    if xn:e|=0x10
    return e
# r0=SCTLR ; mcr p15,0,r0,c1,c0,0 ; mrc p15,0,r1,c1,c0,0 ; str r1,[r2] ; b .
prog=[
 0xE59F0020,            # 0x00 ldr r0,[pc,#0x20] -> 0x28
 mcr(1,0),              # 0x04
 mrc(1,1),              # 0x08 -> r1 = SCTLR readback
 0xE3A02A02|0,          # 0x0C placeholder -> replace with ldr r2,=OUT
 0xE5821000,            # 0x10 str r1,[r2]
 0xEAFFFFFE,            # 0x14 b .
 0x00000000,0x00000000, # 0x18,0x1C
 SCTLR,                 # 0x20
 OUT,                   # 0x24
]
# fix ldr r2 literal: 0x0C: ldr r2,[pc,#imm] -> target 0x24: 0x0C+8+imm=0x24 => imm=0x10
prog[3]=0xE59F2010
uc=unicorn.Uc(unicorn.UC_ARCH_ARM,unicorn.UC_MODE_ARM)
for base,size in ((0,0x1000),(0x1000,0x1000),(CODE,0x1000),(OUT,0x1000),(TTBR,0x4000)):
    uc.mem_map(base,size)
uc.mem_write(0,(0xE3A00022).to_bytes(4,'little')+(0xEAFFFFFE).to_bytes(4,'little'))
uc.mem_write(0x1000,(0xE3A00033).to_bytes(4,'little')+(0xEAFFFFFE).to_bytes(4,'little'))
uc.mem_write(CODE,b''.join(w.to_bytes(4,'little') for w in prog))
uc.mem_write(TTBR, ent(0x1000,3,0,0).to_bytes(4,'little'))
uc.mem_write(TTBR+0x200*4, ent(CODE,3,0,0).to_bytes(4,'little'))
uc.reg_write(UC_ARM_REG_SP,0x20080800)
try:
    uc.emu_start(CODE,CODE+0x14,count=10,timeout=1000000)
except UcError as e:
    print('emu err', e)
rb=struct.unpack('<I',bytes(uc.mem_read(OUT,4)))[0]
print('SCTLR 通过 MCR 写入后 MRC 回读 = 0x%08X（期望 0x%08X）' % (rb,SCTLR))
print('reg_read(C1_C0_2) = 0x%08X' % (uc.reg_read(UC_ARM_REG_C1_C0_2)&0xFFFFFFFF))
# 现在用 reg_write 直接写 SCTLR，再试翻译
uc.reg_write(UC_ARM_REG_C1_C0_2, SCTLR)
uc.reg_write(UC_ARM_REG_PC, 0x0)
try:
    uc.emu_start(0x0,0x8,count=3,timeout=1000000)
except UcError as e:
    print('fetch err', e)
print('reg_write(SCTLR) 后：PC=0x%08X r0=0x%08X（0x22=MMU未生效, 0x33=生效）'
      % (uc.reg_read(UC_ARM_REG_PC)&0xFFFFFFFF, uc.reg_read(UC_ARM_REG_R0)&0xFFFFFFFF))
