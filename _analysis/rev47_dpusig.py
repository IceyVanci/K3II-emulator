
"""rev47：唤醒呈现任务，并按需给 DPU 同步对象发信号，看能否完成一帧。"""
import sys, collections, hashlib, struct, zlib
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

DRV=0x4041E878        # 显示驱动全局
print("驱动全局 0x4041E878 内容:", flush=True)
for off in (0,4,8,0xC,0x14,0x18,0x1C,0x20):
    print("   +0x%02X = 0x%08X"%(off,u32(DRV+off) or 0), flush=True)
obju=u32(DRV+4)
print("同步对象 = 0x%08X, 句柄 = 0x%X"%(obju or 0, (u32(obju+8) or 0) if obju else 0), flush=True)

for base,size in ((0x0F000000,0x1000),):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)

def call(entry,args=(),limit=1_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args[:4]): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
    return done["ok"]

T66=0x409F8008+66*0xF0
W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符":0x024B70D4,"编程DPU":0x024F3C20,
   "取帧":0x024F4050,"取帧2":0x024F405C,"等待DPU":0x024FAC28}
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
for rnd in range(1,7):
    try: st=c.run(entry=pc0,max_ins=c.ins+5_000_000); stop=st["stop_reason"]
    except Exception as e: stop="uc-error:"+repr(e)[:80]
    st66=u8(T66+0x3B); wo=u32(T66+0x4C)
    print("轮%d stop=%-16s 槽66=%s waitobj=0x%08X 命中=%s 显示写=%d 层表写=%d"%(
        rnd,stop,st66,wo or 0,dict(H),sum(DPUW.values()),sum(LAYW.values())), flush=True)
    if sum(LAYW.values())>0 or H.get("图层提交"):
        print("*** 层表被写！***", flush=True); break
    if st66==2 and obju:
        w32(PARAM,u32(obju+8) or 0); w32(PARAM+4,0xFFFFFFFF)
        ok=call(0x0212A7DC,[PARAM],200_000)
        print("    -> 已给 DPU 同步对象(句柄 0x%X)发信号: %s"%(u32(obju+8) or 0, ok), flush=True)
    else:
        print("    -> 槽66 状态 %s，停止"%st66, flush=True); break
print("显示写点:", dict(DPUW.most_common(5)), flush=True)
