
"""把成像任务 + LV 任务一起唤醒，看是否形成"生产者链"给 0x40A02B28 发信号。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
EV=0x40A02B28
LVS=0x41800000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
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
    return done["ok"]
# 先绑定 LVS 并改 LV 任务帧
call(0x02662C04,[LVS],500_000)
TB68=0x409F8008+68*0xF0
sp=u32(TB68+0xE0)
uc.mem_write(sp,((LVS+0x14)&0xFFFFFFFF).to_bytes(4,"little"))
uc.mem_write(sp+0x54,(0x026743B0).to_bytes(4,"little"))
# 唤醒全部候选
CANDS=[17,18,19,20,21,22,23,24,62,70,72,73,75,76,77,79,80,81,68]
for s in CANDS:
    call(0x0213F068,[0x409F8008+s*0xF0,0],300_000)
print("已唤醒 %d 个任务"%len(CANDS))
W=collections.Counter(); K={0x02673390:"LV_init",0x02672CE0:"ctor",0x024F4D14:"upload"}
H=collections.Counter(); D=collections.Counter()
def p(uc,address,size,user):
    if address in K: H[K[address]]+=1
def onw(uc,access,address,size,value,user):
    if EV<=address<EV+0x20:
        W[(address,value,uc.reg_read(UC_ARM_REG_PC))]+=1
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
    print("stop=%s"%st["stop_reason"])
except Exception as e:
    print("异常:",type(e).__name__)
uc.hook_del(hh)
print("关键点:",dict(H))
print("0x40A02B28 的写：%d 次"%sum(W.values()))
for (a,v,pcv),n in W.most_common(8):
    print("   0x%08X <- 0x%08X pc=0x%08X x%d"%(a,v,pcv,n))
print("显示控制器写 %d 次"%sum(D.values()))
print("LV 槽状态=%s"%u8(TB68+0x3B))
