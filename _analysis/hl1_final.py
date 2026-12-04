
"""关键实验：外设供位 + 填好层描述表，看显示编程函数是否把我们的描述符写进控制器。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
STUB=0x0F000FF0; STK=0x0F0007F0
TAB=0x404A7900
LVS=0x41800000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA"); uc.mem_write(LVS,b"\x00"*0x10000)
# 填层描述符：第 0 项用示意值
DESC=[0x20A00000, 512, 368, 2048, 0x0BADF00D, 0x12345678, 0x0ABCDEF0, 0x5A5A5A5A]
for i,v in enumerate(DESC): w32(TAB+i*4, v)
print("已填层描述符 [0]:", [hex(v) for v in DESC])
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]
TB68=0x409F8008+68*0xF0
call(0x02662C04,[LVS],500_000)
# 唤醒全部显示/成像相关任务
for slot in (17,18,19,20,21,22,23,24,62,66,67,68,69,70,72,73,75,76,77,79,80,81):
    call(0x0213F068,[0x409F8008+slot*0xF0,0],300_000)
SAT=set(); D=collections.Counter(); LAY=collections.Counter()
MARK=set([d & 0xFFFFFFFF for d in DESC])
def onr(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000 and address not in SAT:
        SAT.add(address)
        try: uc.mem_write(address,b"\xff"*max(size,4))
        except Exception: pass
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        D[(address,value)]+=1
        if value in MARK: LAY[(address,value)]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0,max_ins=c.ins+50_000_000)
    print("stop=%s"%st["stop_reason"])
except Exception as e:
    print("异常:",type(e).__name__)
print("自动供位=%d  显示控制器写=%d（%d 种）"%(len(SAT),sum(D.values()),len(D)))
print("")
print("**描述符值出现在控制器写里的次数：%d**"%sum(LAY.values()))
for (a,v),n in sorted(LAY.items())[:12]:
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
print("")
print("控制器写样例（前 12 种）：")
for (a,v),n in sorted(D.items())[:12]:
    print("   0x%08X <- 0x%08X x%d"%(a,v,n))
