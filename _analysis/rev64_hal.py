
"""rev64：把缺失的 0x01000000 段映射成零页，看 UI/按键/显示路径会不会开始跑。"""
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
# ★ 映射缺失段为 0（等价于「补一段全 NOP 的 HAL」）
try:
    uc.mem_map(0x01000000,0x40000)
    uc.mem_write(0x01000000,b"\x00"*0x40000)
    print("已映射 0x01000000-0x0103FFFF 为 0", flush=True)
except Exception as e:
    print("映射失败:",e, flush=True)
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
TARGETS=[20,24,66,26,69,71,68]
DPUW=collections.Counter(); LAYW=collections.Counter(); WP=collections.Counter()
HAL=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        DPUW[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address)]+=1
        except Exception: pass
    if 0x404A7800<=address<0x404A7A80: LAYW[(address,value)]+=1
def onc(uc,address,size,user):
    if 0x01000000<=address<0x01040000: HAL[address>>12]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,onc)
for s in TARGETS:
    call(0x0213F068,[TB+s*0xF0,0],200_000)
print("唤醒后:", [(s,u8(TB+s*0xF0+0x3B)) for s in TARGETS], flush=True)
c.timer_enable=True; c._stop_reason=""
for rnd in range(1,7):
    try: st=c.run(entry=pc0,max_ins=c.ins+4_000_000); stop=st["stop_reason"]
    except Exception as e: stop="err:"+repr(e)[:60]
    print("轮%d stop=%-18s 显示写=%d 层表写=%d HAL命中=%s 0x4041E878+4=0x%08X"%(
        rnd,stop,sum(DPUW.values()),sum(LAYW.values()),dict(HAL),u32(0x4041E87C) or 0), flush=True)
    if stop=="strict-unknown-access":
        ent=[e for e in c.journal.records if getattr(e,"reason","")=="strict-reject"]
        if ent:
            e=ent[-1]; print("   ★ 未映射 pc=0x%08X addr=0x%08X"%(getattr(e,"pc",0),getattr(e,"addr",0)), flush=True)
        break
    for s in TARGETS:
        t=TB+s*0xF0
        wo=u32(t+0x4C)
        if wo and u8(t+0x3B)==2:
            hh=u32(wo+8)
            if hh:
                w32(PARAM,hh); w32(PARAM+4,0xFFFFFFFF)
                call(0x0212A7DC,[PARAM],150_000)
