
"""验证补丁是否真的让 bce0 返回 0：在 0x212BCFC 读 r4。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
def run(patch):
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
    C=collections.Counter()
    def p(uc,address,size,user):
        if address==0x0212BCF0:
            C[("at_ldrsb_r0",uc.reg_read(UC_ARM_REG_R0))]+=1
            if patch:
                try: uc.mem_write(uc.reg_read(UC_ARM_REG_R0)+8, b"\x00")
                except Exception as e: C[("patch_fail",str(e)[:30])]+=1
        elif address==0x0212BCFC:
            C[("r4_at_cmp",uc.reg_read(UC_ARM_REG_R4))]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p)
    call(0x02673390,[LVS],limit=2_000_000)
    uc.hook_del(h)
    return C
for patch in (False,True):
    C=run(patch)
    print("=== patch=%s ==="%patch)
    for k,v in C.most_common(6):
        print("   %s : %d"%(str(k),v))
