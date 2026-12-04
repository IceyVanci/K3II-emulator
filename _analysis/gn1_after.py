
"""一次正规信号之后，LV 能走多远？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000; OBJ=0x40A02B28
STUB=0x0F000FF0; STK=0x0F0007F0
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
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA"); uc.mem_write(LVS,b"\x00"*0x10000)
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
TB=0x409F8008+68*0xF0
call(0x02662C04,[LVS],500_000)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB,0],300_000)
c.timer_enable=True; c._stop_reason=""
try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
except Exception: pass
K={0x02673390:"LV_init",0x026743B0:"lv_main",0x02672CE0:"ctor",0x024F4D14:"upload",
   0x024F3BF0:"层表读"}
H=collections.Counter(); LAY=collections.Counter(); D=collections.Counter(); FB=collections.Counter()
def p(uc,address,size,user):
    if address in K: H[K[address]]+=1
def onw(uc,access,address,size,value,user):
    if 0x404A7900<=address<0x404A7980: LAY[(address,value)]+=1
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
    if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
w=u32(OBJ)
print("信号前对象链头=0x%08X  槽68状态=%s"%(w,u8(TB+0x3B)))
ok=call(0x0213F0C8,[w,0x00],300_000)
print("信号(0x0213F0C8)=%s  槽68状态=%s  对象链头=0x%08X"%(ok,u8(TB+0x3B),u32(OBJ) or 0))
c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0,max_ins=c.ins+30_000_000)
    print("30M: stop=%s"%st["stop_reason"])
except Exception as e:
    import traceback
    print("异常:",type(e).__name__,str(e)[:800])
    traceback.print_exc()
uc.hook_del(hh)
print("关键点:",dict(H))
print("层描述表写=%d  显示控制器写=%d  帧缓冲写=%d"%(sum(LAY.values()),sum(D.values()),sum(FB.values())))
for (a,v),n in sorted(LAY.items())[:8]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
for (a,v),n in sorted(D.items())[:8]: print("   显示 0x%08X <- 0x%08X x%d"%(a,v,n))
print("槽68 状态=%s"%u8(TB+0x3B))
