
"""rev51：造一个 T-Kernel 同步对象，塞进显示驱动全局 0x4041E878+4，再唤醒呈现任务。"""
import sys, collections, hashlib, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S

STUB=0x0F000FF0; STK=0x0F0007F0
OBJ=0x41710000; DRV=0x4041E878
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
for base,size in ((0x0F000000,0x1000),(0x41700000,0x20000)):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
uc.mem_write(OBJ,b"\x00"*0x100)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=3_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args[:4]): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    try: c.run(entry=entry,max_ins=c.max_ins)
    except Exception as e: done["ok"]="exc:"+repr(e)[:60]
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
    return done["ok"]

print("构造对象:", call(0x0270BF4C,[OBJ],200_000), flush=True)
print("  之后 OBJ: vtable=0x%08X id=0x%08X"%(u32(OBJ) or 0, u32(OBJ+4) or 0), flush=True)
print("创建内核对象:", call(0x0270C034,[OBJ,0x08,0],500_000), flush=True)
print("  之后 OBJ: vtable=0x%08X id=0x%08X +8=0x%08X +C=0x%08X"%(
    u32(OBJ) or 0, u32(OBJ+4) or 0, u32(OBJ+8) or 0, u32(OBJ+0xC) or 0), flush=True)
w32(DRV+4,OBJ)
print("已把 0x%08X 写进 0x4041E878+4"%OBJ, flush=True)

T66=0x409F8008+66*0xF0
W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符":0x024B70D4,"编程DPU":0x024F3C20,
   "取帧":0x024F405C,"等待":0x024FAC28}
H=collections.Counter(); DPUW=collections.Counter(); LAYW=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: DPUW[(address,value)]+=1
    if 0x404A7800<=address<0x404A7A80: LAYW[(address,value)]+=1
def oncode(uc,address,size,user):
    n=W.get(address)
    if n is not None: H[n]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)
print("唤醒呈现任务:", call(0x0213F068,[T66,0],300_000), "状态=",u8(T66+0x3B), flush=True)
c.timer_enable=True; c._stop_reason=""
for rnd in range(1,6):
    try: st=c.run(entry=pc0,max_ins=c.ins+8_000_000); stop=st["stop_reason"]
    except Exception as e: stop="uc-error:"+repr(e)[:80]
    print("轮%d stop=%-16s 槽66=%s 命中=%s 显示写=%d 层表写=%d"%(
        rnd,stop,u8(T66+0x3B),dict(H),sum(DPUW.values()),sum(LAYW.values())), flush=True)
    if stop=="strict-unknown-access":
        ent=[e for e in c.journal.records if getattr(e,"reason","")=="strict-reject"]
        if ent:
            e=ent[-1]
            print("   ★ 未映射访问: pc=0x%08X addr=0x%08X size=%s kind=%s"%(
                getattr(e,"pc",0), getattr(e,"addr",0), getattr(e,"size","?"), getattr(e,"kind","?")), flush=True)
        break
    if sum(LAYW.values())>0: print("*** 层表被写 ***", flush=True); break
for (a,v),n in sorted(LAYW.items())[:10]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
for (a,v),n in sorted(DPUW.items())[:6]: print("   显示 0x%08X <- 0x%08X x%d"%(a,v,n))