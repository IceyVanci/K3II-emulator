# -*- coding: utf-8 -*-
"""s2_wr2.py —— 长程动态写者追踪 (1.2e9)，报告写入 _analysis/_s2wr2.txt"""
import sys, time, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
OUT=open("_analysis/_s2wr2.txt","w",encoding="utf-8")
def P(*a):
    s=" ".join(str(x) for x in a); OUT.write(s+"\n"); OUT.flush()
LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
OBJ_LO=0x40A02000; OBJ_HI=0x40A04000
N = int(sys.argv[1]) if len(sys.argv)>1 else 1_200_000_000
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
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""; c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]
TB=0x409F8008+68*0xF0
P("== 前置 ==")
P(" call 0x02662C04(LVS)=%s"%call(0x02662C04,[LVS],500_000))
for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
w32(LVS,FAKE_VT)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
P(" make-ready(TCB68)=%s"%call(0x0213F068,[TB,0],300_000))
WR=[]; WR_CNT=collections.Counter(); TARG=[]; BLK=[]; RDY=[]; RDYC=collections.Counter(); TCB68RDY=[]
def onw(uc,access,address,size,value,user):
    WR_CNT[address]+=1
    if address in (0x40A02B28,0x40A02B2C,0x40A02B20,0x40A02B24):
        TARG.append((c.ins,uc.reg_read(UC_ARM_REG_PC),address,value))
    if len(WR)<60000: WR.append((c.ins,uc.reg_read(UC_ARM_REG_PC),address,size,value))
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=OBJ_LO,end=OBJ_HI-1)
K={0x0213F3D8:"block",0x0213F138:"wake1",0x0213F068:"ready_a",0x0213F0C8:"ready_rc",
   0x0213EBA4:"irq_wake",0x0213F4EC:"enqueue",0x0213F02C:"listinit"}
def onk(uc,address,size,user):
    it=K.get(address)
    if it is None: return
    r0=uc.reg_read(UC_ARM_REG_R0); r1=uc.reg_read(UC_ARM_REG_R1); r2=uc.reg_read(UC_ARM_REG_R2)
    lr=uc.reg_read(UC_ARM_REG_LR)
    RDYC[it]+=1
    if it=="block" and len(BLK)<4000: BLK.append((c.ins,r0,r1,r2,lr))
    if it in ("ready_a","ready_rc","wake1","irq_wake"):
        if r0==TB and len(TCB68RDY)<50: TCB68RDY.append((c.ins,it,r0,r1,lr))
        if len(RDY)<40000: RDY.append((c.ins,it,r0,r1,lr))
hk=uc.hook_add(unicorn.UC_HOOK_CODE,onk)
t0=time.time()
c.timer_enable=True; c._stop_reason=""
try: st=c.run(entry=pc0,max_ins=c.ins+N); stop=st["stop_reason"]
except Exception as e: stop="uc-error:"+type(e).__name__+":"+str(e)[:150]
dt=time.time()-t0
uc.hook_del(hw); uc.hook_del(hk)
P("\n== 结果 ==")
P(" 跑 %d 条 用时 %.1f s stop=%s 结束 ins=%d"%(N,dt,stop,c.ins))
P(" 对象区写事件 %d 个, 不同地址 %d 个"%(sum(WR_CNT.values()),len(WR_CNT)))
P(" 内核原语调用计数: %s"%dict(RDYC))
P("\n[关键] 对 0x40A02B20..0x40A02B2F 的写 (%d 次):"%len(TARG))
for ins,pc,addr,val in TARG: P("   ins=%d pc=0x%08X addr=0x%08X val=0x%08X"%(ins,pc,addr,val))
P("\n对象区写入 (pc -> addr) 聚合:")
agg=collections.Counter()
for ins,pc,addr,size,val in WR: agg[(pc,addr)]+=1
for (pc,addr),n in sorted(agg.items(), key=lambda t:-t[1])[:60]:
    P("   pc=0x%08X -> 0x%08X  x%d"%(pc,addr,n))
P("\n阻塞原语调用 (ins, r0=TCB, r1=obj, r2=mask, lr):")
seen=collections.Counter()
for ins,r0,r1,r2,lr in BLK: seen[(r1,lr)]+=1
for (o,lr),n in sorted(seen.items(), key=lambda t:-t[1])[:40]:
    P("   obj=0x%08X lr=0x%08X x%d"%(o,lr,n))
P("\n对 TCB68 的唤醒尝试 (最多 50):")
for rec in TCB68RDY: P("   %s"%str(rec))
P("\n所有 make-ready/wake 调用的 (r0) 去重:")
c2=collections.Counter()
for ins,it,r0,r1,lr in RDY: c2[(it,r0)]+=1
for (it,r0),n in sorted(c2.items(), key=lambda t:-t[1])[:40]:
    P("   %s r0=0x%08X x%d"%(it,r0,n))
P("\n结束状态:")
for a,lab in [(0x40A02B28,"obj+8 head"),(0x40A02B2C,"obj+12 tail"),(0x40A02B20,"obj+0"),
              (0x40A02B24,"obj+4"),(0x40A02B30,"obj+16 id"),(0x40A02B38,"obj+24 attr"),
              (TB+0x3B,"TCB68.status"),(TB+0x4C,"TCB68.waitobj"),(TB+0x00,"TCB68.next")]:
    v=uc.mem_read(a,1)[0] if "status" in lab else u32(a)
    P("   %-14s @0x%08X = 0x%08X"%(lab,a,v or 0))
OUT.close()