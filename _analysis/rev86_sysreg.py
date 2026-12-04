
"""rev86：owner 初始化第一步读 0x0A00000C（未映射）。把它补上，看能否继续。

这一步很关键：0x0A000000 区块在整个启动里从未被访问（基线 unmapped=0），
只有在我们主动调用 owner 初始化时才会读它。说明它是「显示子系统专用」的系统寄存器。
"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S
from k3ii.host.probe import SCRATCH_BASE, STACK_TOP, ensure_scratch

IMG=open("_analysis/p0_image.bin","rb").read()

def trial(value_at_0c, label):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    ensure_scratch(uc)
    # 补 0x0A000000 区块
    try: uc.mem_read(0x0A000000,4)
    except Exception: uc.mem_map(0x0A000000,0x1000)
    uc.mem_write(0x0A000000, b"\x00"*0x1000)
    uc.mem_write(0x0A00000C, (value_at_0c & 0xFFFFFFFF).to_bytes(4,"little"))
    owner = SCRATCH_BASE + 0x2000
    try: uc.mem_read(owner,4)
    except Exception: uc.mem_map(owner,0x1000)
    uc.mem_write(owner, b"\x00"*0x400)

    pc_hits = collections.Counter()
    def onc(uc_,address,size,user): pc_hits[address]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    cpsr0=uc.reg_read(UC_CPSR if False else UC_ARM_REG_CPSR)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,SCRATCH_BASE+0x0FF0)
    uc.reg_write(UC_ARM_REG_SP,STACK_TOP); uc.reg_write(UC_ARM_REG_R0,owner)
    start=c.ins
    c.max_ins=c.ins+3_000_000; c._stop_reason=""
    try: c.run(entry=0x024F1790,max_ins=c.max_ins)
    except Exception as e: pass
    uc.hook_del(h)
    ran=c.ins-start
    def u32(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
        except Exception: return None
    nz=[ "0x%08X"%(u32(owner+i) or 0) for i in range(0,0x30,4)]
    subsys = sum(1 for i in range(0,0x60,4) if (u32(owner+i) or 0) > 0x1000)
    print("%-22s 跑 %-9d 条  owner 前12字非零=%d  子系统槽(>0x1000)=%d" % (
        label, ran, sum(1 for x in nz if x!="0x00000000"), subsys))
    print("        owner[0..0x2C] =", " ".join(nz))
    return

trial(0x00000000, "0x0A00000C = 0")
trial(0x00000001, "0x0A00000C bit0=1")
trial(0xFFFFFFFF, "0x0A00000C = -1")
