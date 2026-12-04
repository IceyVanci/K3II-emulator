
"""rev63：通用任务泵——对多个任务的等待对象用固件事件API置位，看谁能跑起来。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S
STUB=0x0F000FF0; STK=0x0F0007F0; PARAM=0x0F000E00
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
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=500_000):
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
    except Exception: pass
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
    return done["ok"]

TB=0x409F8008
TARGETS=[20,24,66,26,69,71]
print("=== 目标任务的等待对象与句柄 ===", flush=True)
info=[]
for s in TARGETS:
    t=TB+s*0xF0
    wo=u32(t+0x4C)
    h=None
    if wo: h=u32(wo+8)
    info.append((s,t,wo,h))
    print("  槽%2d 状态=%s 等待对象=0x%08X 句柄=%s"%(s,u8(t+0x3B),wo or 0,("0x%X"%h) if h else "?"), flush=True)

DPUW=collections.Counter(); LAYW=collections.Counter(); WP=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        DPUW[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address)]+=1
        except Exception: pass
    if 0x404A7800<=address<0x404A7A80: LAYW[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)

# 先各唤醒一次
for s,t,wo,h in info:
    call(0x0213F068,[t,0],200_000)
print("唤醒后状态:", [(s,u8(t+0x3B)) for s,t,_,_ in info], flush=True)

c.timer_enable=True; c._stop_reason=""
for rnd in range(1,7):
    try: st=c.run(entry=pc0,max_ins=c.ins+4_000_000); stop=st["stop_reason"]
    except Exception as e: stop="err:"+repr(e)[:60]
    print("轮%d stop=%-18s 状态=%s 显示写=%d 层表写=%d 0x4041E878+4=0x%08X"%(
        rnd,stop,[(s,u8(t+0x3B)) for s,t,_,_ in info],sum(DPUW.values()),sum(LAYW.values()),
        u32(0x4041E87C) or 0), flush=True)
    if stop=="strict-unknown-access" or stop.startswith("err"): break
    # 给所有「重新阻塞」的任务补事件
    for s,t,wo0,h in info:
        t2=TB+s*0xF0
        wo=u32(t2+0x4C)
        if wo and u8(t2+0x3B)==2:
            hh=u32(wo+8)
            if hh:
                w32(PARAM,hh); w32(PARAM+4,0xFFFFFFFF)
                call(0x0212A7DC,[PARAM],150_000)
for (pc,a),n in WP.most_common(6): print("   显示写 pc=0x%08X -> 0x%08X x%d"%(pc,a,n))
