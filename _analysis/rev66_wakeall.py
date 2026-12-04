
"""rev66：把所有等待中的任务一次性唤起，看是否有任何路径启动 UI/显示/按键。"""
import sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S
STUB=0x0F000FF0; STK=0x0F0007F0
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=200_000):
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
WATCH={
 "显示owner初始化":0x024F1790,"呈现构造":0x02714B74,"图层提交":0x02714D8C,
 "编程DPU":0x024F3C20,"取帧":0x024F405C,"显示入口":0x026C2550,
 "交换机poll":0x0209C02C,"交换机入口":0x0209C720,"LV_init":0x02673390,"lv_main":0x026743B0,
}
H=collections.Counter(); DPUW=collections.Counter(); LAYW=collections.Counter()
DRVW=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: DPUW[(address,value)]+=1
    if 0x404A7800<=address<0x404A7A80: LAYW[(address,value)]+=1
    if 0x4041E800<=address<0x4041E900: DRVW[(address,value)]+=1
def oncode(uc,address,size,user):
    n=WATCH.get(address)
    if n is not None: H[n]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)

# 一次性唤醒全部「等待」任务
n_wake=0
for s in range(96):
    t=TB+s*0xF0
    if u8(t+0x3B)==2:
        call(0x0213F068,[t,0],120_000); n_wake+=1
print("唤起了 %d 个任务"%n_wake, flush=True)
c.timer_enable=True; c._stop_reason=""
for rnd in range(1,7):
    try: st=c.run(entry=pc0,max_ins=c.ins+6_000_000); stop=st["stop_reason"]
    except Exception as e: stop="err:"+repr(e)[:60]
    print("轮%d stop=%-18s 命中=%s 显示写=%d 层表写=%d 驱动全局写=%d"%(
        rnd,stop,dict(H),sum(DPUW.values()),sum(LAYW.values()),sum(DRVW.values())), flush=True)
    if sum(LAYW.values())>0 or H.get("图层提交") or H.get("交换机poll"):
        print("*** 有突破 ***", flush=True); break
    if stop=="strict-unknown-access":
        ent=[e for e in c.journal.records if getattr(e,"reason","")=="strict-reject"]
        if ent:
            e=ent[-1]; print("   ★ 未映射 pc=0x%08X addr=0x%08X"%(getattr(e,"pc",0),getattr(e,"addr",0)), flush=True)
        break
    # 再次唤醒新阻塞的
    for s in range(96):
        t=TB+s*0xF0
        if u8(t+0x3B)==2: call(0x0213F068,[t,0],120_000)
print("0x4041E878+0=0x%08X +4=0x%08X"%(u32(0x4041E878) or 0,u32(0x4041E87C) or 0), flush=True)
for (pc,a),n in collections.Counter().most_common(0): pass
for (a,v),n in list(DRVW.items())[:8]: print("   驱动全局 0x%08X <- 0x%08X x%d"%(a,v,n))
