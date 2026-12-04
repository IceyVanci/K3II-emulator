
"""抓 0x02795748(sub1, disp+4) 与 0x02795324(sub1) 期间的所有设备写。"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F0007F0
def run_call(fn, r0, r1, label):
    c,_=S.restore(IMG, SNAP, mode="strict", with_devices=True)
    uc=c.mu
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR)|0x80)
    log=[]
    def onw(uc,access,address,size,value,user):
        if address>=0x20000000: log.append(("W",address,size,value,uc.reg_read(UC_ARM_REG_PC)))
    def onr(uc,access,address,size,value,user):
        if address>=0x20000000: log.append(("R",address,size,None,uc.reg_read(UC_ARM_REG_PC)))
    hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    hr=uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
    ret={"ok":False}
    def probe(uc,address,size,user):
        if address==STUB: ret["ok"]=True; unicorn.Uc.emu_stop(uc)
    hp=uc.hook_add(unicorn.UC_HOOK_CODE,probe)
    uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    c.max_ins=c.ins+300_000; c._stop_reason=""
    st=c.run(entry=fn, max_ins=c.max_ins)
    print("=== %s : ret=%s stop=%s 设备访问 %d 次 ==="%(label,ret["ok"],st["stop_reason"],len(log)))
    for k,a,s,v,pc in log[:30]:
        print("    %s addr=0x%08X size=%d val=%s pc=0x%08X"%(k,a,s,v if v is None else "0x%X"%v,pc))
    print("")
run_call(0x02795748, 0x40B627D0, DISP+4, "0x02795748(sub1, disp+4)")
run_call(0x02795324, 0x40B627D0, 0,      "0x02795324(sub1)")
run_call(0x0272ABF4, 0x40B62830, 0,      "0x0272ABF4(sub2)")
