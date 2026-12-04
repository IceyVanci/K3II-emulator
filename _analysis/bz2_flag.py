
"""尝试把 LVS+0x97A3（"需要分配"标志）清零，看 LV 是否跳过分配继续往下走。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
def run(zero_flag):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    try: uc.mem_map(0x00001000,0x3000)
    except Exception: pass
    STUB=0x0F000FF0; STK=0x0F000F00
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS, b"\x00"*0x10000)
    cpsr=uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry,args=(),limit=3000000):
        o={"ok":False}
        def p0(uc,address,size,user):
            if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,cpsr|0x80)
        uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        st=c.run(entry=entry, max_ins=c.max_ins)
        uc.hook_del(h)
        return o["ok"], st["stop_reason"], uc.reg_read(UC_ARM_REG_PC), st["instructions"]
    call(0x02662C04,[LVS]); call(0x02672CE0,[LVS,0])
    # 统计设备写，看有没有进入显示控制器
    import collections
    W=collections.Counter()
    def onw(uc,access,address,size,value,user):
        if 0x20000000<=address<0x30000000 or 0xF8000000<=address<0xFFFF0000: W[address]+=1
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    if zero_flag: uc.mem_write(LVS+0x97A3, b"\x00")
    ok,st,pcv,ins=call(0x02673390,[LVS],limit=8_000_000)
    disp=sum(n for a,n in W.items() if 0x20800000<=a<0x20830000)
    return ok,st,pcv,ins,disp,sum(W.values())
for z in (False,True):
    ok,st,pcv,ins,disp,tot=run(z)
    print("清零标志=%s → 返回=%s stop=%-18s pc=0x%08X 执行%d 设备写%d 显示控制器写%d"%(z,ok,st,pcv,ins,tot,disp))
