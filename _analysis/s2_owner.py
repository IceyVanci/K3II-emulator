# -*- coding: utf-8 -*-
"""s2_owner.py —— 确认谁创建了句柄 0x9A 的对象，以及 LV 的等待调用点"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
OUT=open("_analysis/_s2owner.txt","w",encoding="utf-8")
def P(*a): OUT.write(" ".join(str(x) for x in a)+"\n")
LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
OBJ=0x40A02B28
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def w32(a,v):
    try: uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
    except Exception: pass
for base,size in ((0x0F000000,0x1000),(0x41900000,0x1000),(0x41920000,0x1000)):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA"); uc.mem_write(LVS,b"\x00"*0x10000)
uc.mem_write(FAKE_VT,b"\x00"*0x1000); uc.mem_write(FAKE_STUB,b"\x00"*0x1000)
w32(FAKE_STUB,0xE3A00000); w32(FAKE_STUB+4,0xE12FFF1E)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([R0,R1,R2,R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""; c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]
R0,R1,R2,R3=UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3
P("== 创建前对象状态 ==")
P("  [0x%08X]=0x%08X  [0x%08X]=0x%08X  [+8 handle]=0x%08X"%(OBJ,u32(OBJ) or 0,OBJ+4,u32(OBJ+4) or 0,u32(OBJ+8) or 0))
# 在调用 0x02662C04 期间监控对该对象的写
W=[]
def onw(uc,access,address,size,value,user):
    if OBJ-0x20<=address<OBJ+0x20:
        W.append((c.ins,uc.reg_read(UC_ARM_REG_PC),address,value))
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=OBJ-0x20,end=OBJ+0x1F)
P("\n== 调用 LVS 初始化 0x02662C04(LVS=0x%08X) =="%LVS)
P("  ok=%s"%call(0x02662C04,[LVS],2_000_000))
uc.hook_del(hw)
P("  期间对对象区的写 (%d 次):"%len(W))
for ins,pc,addr,val in W: P("     ins=%d pc=0x%08X addr=0x%08X val=0x%08X"%(ins,pc,addr,val))
P("\n== 创建后 ==")
for off in range(0,0x20,4):
    P("  obj+0x%02X @0x%08X = 0x%08X"%(off,OBJ+off,u32(OBJ+off) or 0))
P("  句柄 = %d (0x%X)"%(u32(OBJ+8) or 0, u32(OBJ+8) or 0))
# 找句柄被存到哪：扫 0x41800000 区与 0x40300000..0x40320000
P("\n== 句柄 0x9A 被保存到哪儿？（扫 DRAM 常见全局区）==")
hv=u32(OBJ+8) or 0
hits=[]
for base,size in ((0x40000000,0x00400000),(0x41800000,0x00010000),(0x40A00000,0x00100000)):
    for a in range(base,base+size,4):
        if u32(a)==hv: hits.append(a)
P("  命中 %d 处（前 40）:"%len(hits))
for a in hits[:40]: P("     0x%08X"%a)
# LV 等待调用点
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
TB=0x409F8008+68*0xF0
for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
w32(LVS,FAKE_VT)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB,0],300_000)
WA=[]
def onw2(uc,address,size,user): pass
def onk(uc,address,size,user):
    WA.append((c.ins,uc.reg_read(UC_ARM_REG_LR),uc.reg_read(UC_ARM_REG_R0)))
h1=uc.hook_add(unicorn.UC_HOOK_CODE,onk,begin=0x0212AB44,end=0x0212AB44)
h2=uc.hook_add(unicorn.UC_HOOK_CODE,onk,begin=0x0212A9C8,end=0x0212A9C8)
c.timer_enable=True; c._stop_reason=""
try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
except Exception as e: P("  run err %r"%e)
uc.hook_del(h1); uc.hook_del(h2)
P("\n== 等待包装器 0x0212AB44 / 等待API 0x0212A9C8 的调用点 (ins, LR, r0) ==")
for r in WA[:40]: P("   ins=%d LR=0x%08X r0=0x%08X"%r)
P("\n== 最终：TCB68 ==")
P("  status=%d waitobj=0x%08X"%(uc.mem_read(TB+0x3B,1)[0], u32(TB+0x4C) or 0))
OUT.close()
