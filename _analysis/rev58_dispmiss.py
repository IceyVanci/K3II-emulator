
"""rev57：唤醒显示驱动任务（槽20/槽24），看 0x4041E878 是否被初始化。"""
import sys, collections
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
TB=0x409F8008
T20=TB+20*0xF0; T24=TB+24*0xF0
print("唤醒前 0x4041E878: +0=0x%08X +4=0x%08X"%(u32(0x4041E878) or 0,u32(0x4041E87C) or 0), flush=True)
print("槽20 唤醒:", call(0x0213F068,[T20,0],300_000), "状态=",u8(T20+0x3B), flush=True)
print("槽24 唤醒:", call(0x0213F068,[T24,0],300_000), "状态=",u8(T24+0x3B), flush=True)
DPUW=collections.Counter(); WP=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        DPUW[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address)]+=1
        except Exception: pass
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
for rnd in range(1,6):
    try: st=c.run(entry=pc0,max_ins=c.ins+8_000_000); stop=st["stop_reason"]
    except Exception as e: stop="err:"+repr(e)[:70]
    print("轮%d stop=%-20s 槽20=%s 槽24=%s 显示写=%d"%(
        rnd,stop,u8(T20+0x3B),u8(T24+0x3B),sum(DPUW.values())), flush=True)
    print("   0x4041E878 +0=0x%08X +4=0x%08X +0xC=0x%08X"%(u32(0x4041E878) or 0,u32(0x4041E87C) or 0,u32(0x4041E884) or 0), flush=True)
    if stop=="strict-unknown-access":
        ent=[e for e in c.journal.records if getattr(e,"reason","")=="strict-reject"]
        if ent:
            e=ent[-1]
            print("   ★ 未映射访问: pc=0x%08X addr=0x%08X size=%s kind=%s"%(
                getattr(e,"pc",0),getattr(e,"addr",0),getattr(e,"size","?"),getattr(e,"kind","?")), flush=True)
        break
    if stop.startswith("err"): break
for (pc,a),n in WP.most_common(8): print("   写点 pc=0x%08X -> 0x%08X x%d"%(pc,a,n))