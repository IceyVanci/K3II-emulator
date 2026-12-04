
"""直接调用 LVS 绑定函数 0x02662C04(LVS)，一步填好所有子对象。"""
import sys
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
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
cpsr=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2000000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"], uc.reg_read(UC_ARM_REG_PC)
ok,st,pcv=call(0x02662C04,[LVS])
print("绑定函数 0x02662C04(LVS) 返回=%s stop=%s pc=0x%08X"%(ok,st,pcv))
print("")
print("=== 绑定后的 LVS 字段 ===")
for off in (0x972C,0x9730,0x9734,0x9738,0x973C,0x9740,0x9744,0x9748,0x974C,0x9750,0x9754,0x9758,0x9760,0x9764,0x976C):
    v=int.from_bytes(bytes(uc.mem_read(LVS+off,4)),"little")
    mark=""
    if 0x40000000<=v<0x41200000: mark="  (RAM 对象)"
    elif 0x02000000<=v<0x03000000: mark="  (镜像内)"
    print("   LVS+0x%04X = 0x%08X%s"%(off,v,mark))
if ok:
    ok2,st2,pcv2=call(0x02672CE0,[LVS,0])
    print("")
    print("LVS 构造 0x02672CE0(LVS,0) 返回=%s stop=%s pc=0x%08X"%(ok2,st2,pcv2))
