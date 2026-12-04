# -*- coding: utf-8 -*-
"""s2_wr.py —— 动态写者追踪：LV 场景下监控 0x40A02000-0x40A03FFF 的所有写，
并记录内核原语(阻塞/唤醒)的调用参数与调用者。"""
import sys, time, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
OBJ_LO=0x40A02000; OBJ_HI=0x40A04000
LV_MAIN=0x026743B0
N = int(sys.argv[1]) if len(sys.argv)>1 else 40_000_000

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
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS,b"\x00"*0x10000)
uc.mem_write(FAKE_VT,b"\x00"*0x1000)
uc.mem_write(FAKE_STUB,b"\x00"*0x1000)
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
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]

TB=0x409F8008+68*0xF0
print("== 前置：绑定 LVS 子对象 / 假虚表 / 改槽68保存帧 ==")
print("  call 0x02662C04(LVS) ok=%s"%call(0x02662C04,[LVS],500_000))
for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
w32(LVS,FAKE_VT)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,LV_MAIN)
print("  槽68 SP=0x%08X  entry@0x%08X=0x%08X"%(sp,sp+0x54,u32(sp+0x54)))
print("  make-ready(TCB68) ok=%s"%call(0x0213F068,[TB,0],300_000))

# ---- 钩子 ----
WR=[]        # (ins, pc, addr, size, value)
WR_CNT=collections.Counter()
BLK=[]       # 阻塞原语调用
RDY=[]       # make-ready 调用
MAXREC=200000
def onw(uc,access,address,size,value,user):
    WR_CNT[address]+=1
    if len(WR)<MAXREC:
        try: pc=uc.reg_read(UC_ARM_REG_PC)
        except Exception: pc=0
        WR.append((c.ins,pc,address,size,value))
hw=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=OBJ_LO,end=OBJ_HI-1)

K_BLOCK={0x0213F3D8:"block",0x0213F138:"wake1",0x0213F068:"ready",0x0213F0C8:"ready_rc",
         0x0213EBA4:"irq_wake",0x021365E0:"ctxsw"}
def onk(uc,address,size,user):
    it=K_BLOCK.get(address)
    if it is None: return
    r=[uc.reg_read(x) for x in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_LR)]
    tgt = BLK if it=="block" else RDY
    if len(tgt)<20000:
        tgt.append((c.ins,it,address,r[0],r[1],r[2],r[3]))
hk=uc.hook_add(unicorn.UC_HOOK_CODE,onk)

t0=time.time()
c.timer_enable=True; c._stop_reason=""
try: st=c.run(entry=pc0,max_ins=c.ins+N); stop=st["stop_reason"]
except Exception as e: stop="uc-error:"+type(e).__name__+":"+str(e)[:120]
dt=time.time()-t0
uc.hook_del(hw); uc.hook_del(hk)

print("\n== 运行结果 ==")
print("  跑 %d 条, 用时 %.1f s, stop=%s, 结束 ins=%d"%(N,dt,stop,c.ins))
print("  对象区写入事件 %d 个, 涉及 %d 个不同地址"%(sum(WR_CNT.values()),len(WR_CNT)))
print("  阻塞原语调用 %d 次, 唤醒类调用 %d 次"%(len(BLK),len(RDY)))

print("\n== 对象区写入：按 (pc -> addr) 聚合 ==")
agg=collections.Counter()
for ins,pc,addr,size,val in WR:
    agg[(pc,addr)]+=1
for (pc,addr),n in sorted(agg.items(), key=lambda t:-t[1])[:80]:
    print("   写 pc=0x%08X -> 0x%08X  x%d"%(pc,addr,n))

print("\n== 对象区写入：前 120 条明细 (ins, pc, addr, size, value) ==")
for i,(ins,pc,addr,size,val) in enumerate(WR[:120]):
    print("   #%d ins=%d pc=0x%08X -> 0x%08X size=%d val=0x%08X"%(i,ins,pc,addr,size,val))

print("\n== 阻塞原语(0x0213F3D8) 调用明细 ==")
for ins,it,ad,r0,r1,r2,lr in BLK:
    print("   ins=%d r0(TCB)=0x%08X r1(obj)=0x%08X r2(mask)=0x%08X lr=0x%08X"%(ins,r0,r1,r2,lr))

print("\n== make-ready/wake 调用明细 ==")
for ins,it,ad,r0,r1,r2,lr in RDY:
    print("   ins=%d %s r0=0x%08X r1=0x%08X lr=0x%08X"%(ins,it,r0,r1,lr))

print("\n== 结束时关键状态 ==")
for a,lab in [(0x40A02B28,"0x40A02B28"),(0x40A02B2C,"+4"),(0x40A02B08,"前节点"),
              (TB+0x3B,"TCB68.status"),(TB+0x4C,"TCB68.waitobj"),(TB+0x00,"TCB68.next"),(TB+0x04,"TCB68.prev")]:
    b=uc.mem_read(a,1)[0] if lab.endswith("status") else u32(a)
    print("   %-14s @0x%08X = 0x%08X"%(lab,a,b or 0))
