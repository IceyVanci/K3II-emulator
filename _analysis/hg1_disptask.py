
"""填好层描述表 + 唤醒显示任务，看控制器是否被写入真实图层参数。"""
import sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
STUB=0x0F000FF0; STK=0x0F0007F0
TAB=0x404A7900
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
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
# 打印槽 60..70 的 main，确认显示任务
for slot in range(60,72):
    TB=0x409F8008+slot*0xF0
    obj=u32(TB+0x0C); vt=u32(obj) if obj else None
    main=u32(vt+8) if vt else None
    print("槽%-2d main=0x%08X 状态=%s"%(slot, main or 0, u8(TB+0x3B)))
print("")
# 层描述符：先按"第0字=帧缓冲地址，后续=宽/高/步长"的猜测填
W32=512; H32=368; STRIDE=W32*4
desc=[0x20A00000, W32, H32, STRIDE, 0, 0, 0, 0]
for i,v in enumerate(desc): w32(TAB+i*4, v)
print("已填层描述符:", [hex(v) for v in desc])
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: W[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
# 唤醒 66、67、68、69 等显示相关任务
for slot in (62,63,64,65,66,67,68,69):
    call(0x0213F068,[0x409F8008+slot*0xF0,0],300_000)
c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0,max_ins=c.ins+30_000_000)
    print("stop=%s"%st["stop_reason"])
except Exception as e:
    print("异常:",type(e).__name__)
print("显示控制器写 %d 次（%d 种）"%(sum(W.values()),len(W)))
for (a,v),n in sorted(W.items())[:20]:
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
