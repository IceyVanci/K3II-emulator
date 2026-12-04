
"""绕开互斥锁，逐个调用 0x02714F54 内部的 4 个子调用（它们才是真正干活的）。

  0x2795748([disp+0x1C], disp+4)
  0x2795324([disp+0x1C])
  0x272AE9C([disp+0x20], disp+4)
  0x272ABF4([disp+0x20])
"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
def u32(a,c=None):
    try: return int.from_bytes(bytes((c.mu if c else uc).mem_read(a,4)),"little")
    except Exception: return None
c0,_=S.restore(IMG, SNAP, mode="strict", with_devices=True)
DISP=0x40BBDA60
S1=u32(DISP+0x1C,c0); S2=u32(DISP+0x20,c0)
print("disp=0x%08X  [disp+1C]=0x%08X  [disp+20]=0x%08X"%(DISP,S1 or 0,S2 or 0))
STUB=0x0F000FF0; STK=0x0F0007F0
CASES=[("0x02795748(sub1, disp+4)",0x02795748,None,"pair"),
       ("0x02795324(sub1)",0x02795324,None,"one"),
       ("0x0272AE9C(sub2, disp+4)",0x0272AE9C,None,"pair"),
       ("0x0272ABF4(sub2)",0x0272ABF4,None,"one")]
for name,fn,_,kind in CASES:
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
    h=uc.hook_add(unicorn.UC_HOOK_CODE, probe)
    A=u32(DISP+0x1C,c); B=u32(DISP+0x20,c)
    obj = A if "sub1" in name else B
    uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
    uc.reg_write(UC_ARM_REG_R0, obj)
    uc.reg_write(UC_ARM_REG_R1, DISP+4 if kind=="pair" else 0)
    c.max_ins=c.ins+300_000; c._stop_reason=""
    n0=len(c.journal.records); dw0=c.router.writes
    st=c.run(entry=fn, max_ins=c.max_ins)
    js=c.journal.records[n0:]
    mmio=[r for r in js if r.kind not in ("EXCEPTION",) and r.addr>=0x20000000]
    print("")
    print("=== %s : r0=0x%08X ==="%(name,obj or 0))
    print("    ret=%s stop=%s journal+%d devw+%d"%(ret["ok"],st["stop_reason"],len(js),c.router.writes-dw0))
    for r in js[:10]:
        print("      pc=0x%08X %s addr=0x%08X size=%d val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
