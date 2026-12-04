
"""把层描述表填上带标记的描述符，调用显示编程函数，反推字段→寄存器映射。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
STUB=0x0F000FF0; STK=0x0F0007F0
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
# 找层描述表基址字面量
def img32(a):
    o=a-0x02000000
    return int.from_bytes(IMG[o:o+4],"little") if 0<=o<=len(IMG)-4 else 0
print("0x024F4B60 的 ldr r0,[pc,#-0xf78] → 字面量@0x%08X = 0x%08X"%(
    0x024F4B68-0xF78, img32(0x024F4B68-0xF78)))
TAB=img32(0x024F4B68-0xF78)
MARK=[0x11111111,0x22222222,0x33333333,0x44444444,0x55555555,0x66666666,0x77777777,0x88888888]
for i,v in enumerate(MARK):
    w32(TAB+i*4, v)
print("已写入表 0x%08X："%TAB, [hex(v) for v in MARK])
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: W[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]
# 需要一个上下文对象；先用全零缓冲试
CTX=0x41A00000
try: uc.mem_read(CTX,4)
except Exception: uc.mem_map(CTX,0x1000)
uc.mem_write(CTX,b"\x00"*0x1000)
w32(CTX+0x2C, 0)      # 层索引 = 0
ok=call(0x024F4B20,[CTX],200_000)
print("调用 0x024F4B20 返回 =",ok)
print("显示控制器写 %d 次："%sum(W.values()))
for (a,v),n in sorted(W.items())[:24]:
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
