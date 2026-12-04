
"""改帧启动 LV 后，它到底卡在哪：抓阻塞参数与最后的执行位置。"""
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
TB=0x409F8008+68*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args):
        uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
call(0x02662C04,[LVS],500_000)
SP=u32(TB+0xE0)
uc.mem_write(SP, ((LVS+0x14)&0xFFFFFFFF).to_bytes(4,"little"))
uc.mem_write(SP+0x54, (0x026743B0).to_bytes(4,"little"))
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,TB); uc.reg_write(UC_ARM_REG_R1,0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
B=collections.Counter(); pend={}; RES=collections.Counter(); K={0x02673390:"LV_init",0x02672CE0:"ctor"}
H=collections.Counter()
def p(uc,address,size,user):
    if address in K: H[K[address]]+=1
    if address==0x0213F3D8 and uc.reg_read(UC_ARM_REG_R0)==TB:
        B[(uc.reg_read(UC_ARM_REG_R1),uc.reg_read(UC_ARM_REG_R2),uc.reg_read(UC_ARM_REG_LR))]+=1
    if address==0x02544CB8: pend["r1"]=uc.reg_read(UC_ARM_REG_R1)
    elif address==0x02544CBC:
        v=pend.pop("r1",None)
        if v is not None: RES[((v>>16)&0xFFFF,uc.reg_read(UC_ARM_REG_R0))]+=1
hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
uc.hook_del(hh)
print("stop=%s 关键点=%s"%(st["stop_reason"],dict(H)))
print("")
print("槽 68 的阻塞调用（等待对象, 掩码, 返回地址）：")
for (a,b,lr),n in B.most_common(6):
    print("   obj=0x%08X flags=0x%08X lr=0x%08X x%d"%(a,b,lr,n))
print("")
print("内核服务画像：")
for (cl,r0),n in RES.most_common(10):
    print("   服务类 0x%04X 返回 0x%08X x%d"%(cl,r0,n))
print("")
print("槽68 状态=%s  等待对象=0x%08X"%(u8(TB+0x3B),u32(TB+0x4C) or 0))
