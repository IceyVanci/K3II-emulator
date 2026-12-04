
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
print("engine flags: pending_irq=%s irq_due=%s wfi_resume=%s max_ins=%s ins=%d"%(
    c._pending_irq, c._irq_due, c._wfi_resume, c.max_ins, c.ins))
BUF=0x40D00000
STUB=0x0F000FF0
try: uc.mem_read(0x0F000000,4)
except Exception:
    uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
zero=b"\x00"*0x1000
for k in range(0,0xE000,0x1000):
    try: uc.mem_write(BUF+k, zero)
    except Exception: uc.mem_map(BUF+k,0x1000); uc.mem_write(BUF+k, zero)
hit={"ret":False}
def probe(uc,address,size,user):
    if address==STUB:
        hit["ret"]=True; uc.emu_stop()
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)
uc.reg_write(UC_ARM_REG_LR, STUB)
uc.reg_write(UC_ARM_REG_R0, BUF)
uc.reg_write(UC_ARM_REG_R1, 0)
c.max_ins=c.ins+5_000_000
c._stop_reason=""
n0=len(c.journal.records)
st=c.run(entry=0x02672CE0, max_ins=c.max_ins)
print("stop=%s ins=%d returned=%s pc=0x%08X"%(st["stop_reason"],st["instructions"],hit["ret"],uc.reg_read(UC_ARM_REG_PC)))
print("journal +%d"%(len(c.journal.records)-n0))
for r in c.journal.records[n0:n0+12]:
    print("   pc=0x%08X %s addr=0x%08X size=%d val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
print("")
for off in (0x00,0x04,0x08,0x1C,0x20,0x24,0x44,0x9758,0x9AF8,0x9B10,0xAC8C,0xACAD,0xD258):
    print("   [+0x%04X] = 0x%08X"%(off,u32(BUF+off) or 0))
