
"""细看槽 89（LV 启动后新出现的槽）：它是不是一个真实任务？会不会跑？"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
T89=0x409F8008+89*0xF0
print("槽 89 TCB 起始 = 0x%08X"%T89)
print("=== 唤醒前 ===")
for k in range(0,16):
    print("   +0x%02X = 0x%08X"%(k*4,u32(T89+k*4) or 0))
TB=0x409F8008+68*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args):
        uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
call(0x02662C04,[LVS],500_000)
sp=u32(TB+0xE0)
uc.mem_write(sp,((LVS+0x14)&0xFFFFFFFF).to_bytes(4,"little"))
uc.mem_write(sp+0x54,(0x026743B0).to_bytes(4,"little"))
call(0x0213F068,[TB,0],300_000)
# 监视槽 89 TCB 的写
W=collections.Counter()
def onw(uc,access,address,size,value,user):
    if T89<=address<T89+0xF0:
        W[(address,value,uc.reg_read(UC_ARM_REG_PC))]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
try: c.run(entry=pc0, max_ins=c.ins+15_000_000)
except Exception as e: print("异常",e)
print("")
print("=== 槽 89 TCB 的写：%d 次 ==="%sum(W.values()))
for (a,v,pcv),n in W.most_common(12):
    print("   +0x%02X <- 0x%08X pc=0x%08X x%d"%(a-T89,v,pcv,n))
print("")
print("=== 唤醒后 ===")
for k in range(0,16):
    print("   +0x%02X = 0x%08X"%(k*4,u32(T89+k*4) or 0))
print("状态字节 +0x3B = %s"%(u8(T89+0x3B)))
