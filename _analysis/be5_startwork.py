
"""合法调用固件自己的「显示 start-work」：0x02714F54(disp=0x40BBDA60)。

这是**实验性刺激**（等价于固件内部决定刷新一次屏幕），不是固件补丁：
  * 不改镜像、不改设备模型；
  * 入参对象由固件自己的数据链算出（[app+0x2C]，app 是固件自己的单例 0x024F1748）；
  * 只是在空闲态替固件调用它自己的一次内部调用。
"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,
                               UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
c,_=S.restore(IMG, SNAP, mode="strict", with_devices=True)
uc=c.mu
DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F000800
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
pc0=uc.reg_read(UC_ARM_REG_PC); sp0=uc.reg_read(UC_ARM_REG_SP); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
print("idle: pc=0x%08X sp=0x%08X cpsr=0x%08X"%(pc0,sp0,cpsr0))
print("调用前 byte[disp+0x44]=%s"%u8(DISP+0x44))
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
ret={"ok":False}
def probe(uc,address,size,user):
    if address==STUB: ret["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE, probe)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, DISP); uc.reg_write(UC_ARM_REG_R1, 0)
c.max_ins=c.ins+500_000; c._stop_reason=""
n0=len(c.journal.records); dw0=c.router.writes
st=c.run(entry=0x02714F54, max_ins=c.max_ins)
print("")
print("调用结果: ret=%s stop=%s pc=0x%08X journal+%d devw+%d"%(
    ret["ok"],st["stop_reason"],uc.reg_read(UC_ARM_REG_PC),len(c.journal.records)-n0,c.router.writes-dw0))
for r in c.journal.records[n0:n0+12]:
    print("   pc=0x%08X %s addr=0x%08X size=%d val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
print("调用后 byte[disp+0x44]=%s"%u8(DISP+0x44))
uc.hook_del(h)
