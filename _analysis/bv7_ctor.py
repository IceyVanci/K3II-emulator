
"""试验：零补丁调用 LVS 构造函数 0x02672CE0(LVS)，看它能不能在干净上下文里跑通。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LVS=0x41800000
# 确认这块区域是空的
cur=bytes(uc.mem_read(LVS,0x1000))
print("0x%08X 当前前 16 字节: %s"%(LVS,cur[:16].hex()))
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,LVS)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+2_000_000; c._stop_reason=""
st=c.run(entry=0x02672CE0, max_ins=c.max_ins)
uc.hook_del(h)
print("LVS 构造: 返回=%s stop=%s 执行=%d 停在 pc=0x%08X"%(o["ok"],st["stop_reason"],st["instructions"],uc.reg_read(UC_ARM_REG_PC)))
try:
    recs=list(c.journal.records)
    for r in recs[-3:]:
        print("   journal: pc=0x%08X kind=%s addr=0x%08X reason=%s"%(r.pc,r.kind,r.addr,r.reason))
except Exception as e: print("journal:",e)
print("")
print("=== 构造后 LVS 关键字段 ===")
for off in (0x9750,0x9754,0x9758,0x9AF8,0x9B10,0xACAC,0xACAD,0xD258):
    try: v=int.from_bytes(bytes(uc.mem_read(LVS+off,4)),"little")
    except Exception: v=None
    print("   LVS+0x%05X = 0x%08X"%(off,v if v is not None else 0))
