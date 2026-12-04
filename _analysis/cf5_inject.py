
"""分别测两道校验在 LV 里的返回值，并测"注入 per-CPU cur + 清 +8"能否让两道都通过。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
def run(inject):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    STUB=0x0F000FF0; STK=0x0F000F00
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS, b"\x00"*0x10000)
    base=uc.reg_read(UC_ARM_REG_CPSR)
    def call(entry,args=(),limit=2000000):
        o={"ok":False}
        def p0(uc,address,size,user):
            if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
        h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
        c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
        c.timer_enable=False; c.irq_period=0
        uc.reg_write(UC_ARM_REG_CPSR,base|0x80)
        uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
        for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
        c.max_ins=c.ins+limit; c._stop_reason=""
        st=c.run(entry=entry, max_ins=c.max_ins)
        uc.hook_del(h)
        return o["ok"], st["stop_reason"]
    call(0x02662C04,[LVS],limit=500000); call(0x02672CE0,[LVS,0],limit=3000000)
    uc.mem_write(LVS+0x97A3, b"\x00")
    if inject:
        uc.mem_write(0x409F6820,(0x409F8008).to_bytes(4,"little"))   # cur = 一个真实 TCB
        uc.mem_write(0x409F6828,b"\x00")                             # +8 = 0
    C=collections.Counter()
    def p(uc,address,size,user):
        if inject and address==0x0212BCF0:
            uc.mem_write(0x409F6828,b"\x00")
        if inject and address==0x02128094:   # 进入 0x2128094 前，保持 cur 非零
            if int.from_bytes(bytes(uc.mem_read(0x409F6820,4)),"little")==0:
                uc.mem_write(0x409F6820,(0x409F8008).to_bytes(4,"little"))
        if address==0x0212E9A8: C[("bce0",uc.reg_read(UC_ARM_REG_R0))]+=1
        elif address==0x0212E9B8: C[("bc90",uc.reg_read(UC_ARM_REG_R0))]+=1
        elif address==0x0212E9C4: C["err"]+=1
        elif address==0x0212E9D0: C["pass"]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p)
    call(0x02673390,[LVS],limit=3_000_000)
    uc.hook_del(h)
    return C
for inj in (False,True):
    C=run(inj)
    print("=== 注入 per-CPU cur/+8 = %s ==="%inj)
    for k,v in C.most_common(8):
        print("   %s : %d"%(str(k),v))
