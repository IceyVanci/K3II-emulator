
import sys, struct
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
OBJ=0x4047CC28
TARGETS=[(2,0x0271FFF0),(23,0x027438BC),(24,0x02743934),(25,0x02743964),(4,0x02720124)]
STUB=0x0F000FF0; STK=0x0F000800
for k,v in TARGETS:
    c,_=S.restore(IMG, SNAP, mode="strict", with_devices=True)
    uc=c.mu
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR)|0x80)
    ret={"ok":False}
    def probe(uc,address,size,user,_r=ret):
        if address==STUB: _r["ok"]=True; unicorn.Uc.emu_stop(uc)
    uc.hook_add(unicorn.UC_HOOK_CODE, probe)
    uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
    uc.reg_write(UC_ARM_REG_R0, OBJ); uc.reg_write(UC_ARM_REG_R1, 0)
    c.max_ins=c.ins+300_000; c._stop_reason=""
    n0=len(c.journal.records)
    st=c.run(entry=v, max_ins=c.max_ins)
    print("=== [%d] 0x%08X ret=%s stop=%s ==="%(k,v,ret["ok"],st["stop_reason"]))
    for r in c.journal.records[n0:n0+14]:
        print("    pc=0x%08X %s addr=0x%08X size=%d val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
    print("")
