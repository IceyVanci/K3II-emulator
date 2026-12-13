
import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_INTR, UcError
from unicorn.arm_const import *
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9, UC_CPU_ARM_CORTEX_A15
CODE=0x20000000; TTBR=0x40000000; SCTLR=0x00C5127F
def mcr(crn,rt): return 0xEE000F10 | (crn<<16) | (rt<<12)
def mrc(crn,rt): return 0xEE100F10 | (crn<<16) | (rt<<12)
def ent(pa,ap,xn,dom):
    e=0x2|(pa&0xFFF00000)|((ap&3)<<10)|((dom&0xF)<<5)|0xC
    if xn:e|=0x10
    return e
BOOT=[0xE3E00000, mcr(3,0), 0xE59F0018, mcr(2,0), 0xE59F0014, mcr(1,0),
      0xE59F0010, 0xE1A0F000,
      TTBR, SCTLR, 0]
# 0x08 ldr r0,[pc,#0x18]: 0x08+8+0x18=0x28 -> 0x28?? adjust: literals at 0x20,0x24,0x28
BOOT[2]=0xE59F0010   # 0x08: 0x08+8+0x10=0x20 -> TTBR
BOOT[4]=0xE59F000C   # 0x10: 0x10+8+0x0C=0x24 -> SCTLR
BOOT[6]=0xE59F0008   # 0x18: 0x18+8+0x08=0x28 -> 0

def case(name, model=None, via_regwrite=False):
    uc=unicorn.Uc(unicorn.UC_ARCH_ARM,unicorn.UC_MODE_ARM)
    if model is not None:
        try:
            uc.ctl_set_cpu_model(model)
        except Exception as e:
            print(name,'ctl_set_cpu_model 失败',e)
    for base,size in ((0,0x1000),(0x1000,0x1000),(CODE,0x1000),(0x20080000,0x1000),(TTBR,0x4000)):
        uc.mem_map(base,size)
    uc.mem_write(0,(0xE3A00022).to_bytes(4,'little')+(0xEAFFFFFE).to_bytes(4,'little'))
    uc.mem_write(0x1000,(0xE3A00033).to_bytes(4,'little')+(0xEAFFFFFE).to_bytes(4,'little'))
    uc.mem_write(CODE,b''.join(w.to_bytes(4,'little') for w in BOOT))
    uc.mem_write(TTBR, ent(0x1000,3,0,0).to_bytes(4,'little'))
    uc.mem_write(TTBR+0x200*4, ent(CODE,3,0,0).to_bytes(4,'little'))
    seq=[]; intr=[]
    def onc(u,a,s,user):
        seq.append(a)
        if len(seq)>20: u.emu_stop()
    def oni(u,i,user):
        intr.append(i); u.emu_stop()
    uc.hook_add(UC_HOOK_CODE,onc); uc.hook_add(UC_HOOK_INTR,oni)
    uc.reg_write(UC_ARM_REG_SP,0x20080800)
    if via_regwrite:
        uc.reg_write(UC_ARM_REG_C1_C0_2, SCTLR)
        uc.reg_write(UC_ARM_REG_PC, 0x0)
        start=0x0
    else:
        try:
            uc.emu_start(CODE,CODE+0x1C,count=20,timeout=1000000)
        except UcError as e:
            print(name,'bootstrap err',e)
        start=0x2000001C
    try:
        uc.emu_start(start,0xFFFFFFF0,count=6,timeout=1000000)
    except UcError as e:
        print(name,'fetch err',e)
    print('[%-42s] r0=0x%08X sctlr_rb=0x%08X intr=%r seq=%r'
          % (name, uc.reg_read(UC_ARM_REG_R0)&0xFFFFFFFF,
             uc.reg_read(UC_ARM_REG_C1_C0_2)&0xFFFFFFFF, intr[:2],
             [hex(a) for a in seq[-4:]]))

case('默认模型(A15?) + MCR 开 MMU', None)
case('A9 模型 + MCR 开 MMU', UC_CPU_ARM_CORTEX_A9)
case('A15 模型 + MCR 开 MMU', UC_CPU_ARM_CORTEX_A15)
case('默认模型 + reg_write(SCTLR)', None, via_regwrite=True)
case('A9 模型 + reg_write(SCTLR)', UC_CPU_ARM_CORTEX_A9, via_regwrite=True)