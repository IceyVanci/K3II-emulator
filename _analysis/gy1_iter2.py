
"""迭代驱动 LV：假虚表 + 每次阻塞都用内核原语发信号，最多 100 轮。"""
import sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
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
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]
TB=0x409F8008+68*0xF0
call(0x02662C04,[LVS],500_000)
for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
w32(LVS,FAKE_VT)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB,0],300_000)
SAT=set(); D=collections.Counter(); LAY=collections.Counter(); FB=collections.Counter()
def onr(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000 and address not in SAT:
        SAT.add(address)
        try: uc.mem_write(address,b"\xff"*max(size,4))
        except Exception: pass
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
    if 0x404A7900<=address<0x404A7980: LAY[(address,value)]+=1
    if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
except Exception: pass
LOG=[]
for it in range(18):
    st68=u8(TB+0x3B)
    wobj=u32(TB+0x4C) or 0
    if st68==2 and wobj>=0x40000000:
        head=u32(wobj)
        if head and head!=wobj:
            ok=call(0x0213F0C8,[head,0x00],300_000)
            LOG.append((it,"sig",hex(wobj),ok))
        else:
            LOG.append((it,"empty",hex(wobj),False)); break
    elif st68==1:
        LOG.append((it,"run",hex(wobj),False))
    else:
        LOG.append((it,"state%s"%st68,hex(wobj),False))
    c.timer_enable=True; c._stop_reason=""
    try: c.run(entry=uc.reg_read(UC_ARM_REG_PC),max_ins=c.ins+2_000_000)
    except Exception as e:
        LOG.append((it,"exc",type(e).__name__,False)); break
print("迭代 %d 轮"%len(LOG))
for r in LOG[:40]: print("   ",r)
print("")
print("自动供位=%d  显示控制器写=%d  层表写=%d  帧缓冲写=%d（%d 页）"%(
    len(SAT),sum(D.values()),sum(LAY.values()),sum(FB.values()),len(FB)))
for (a,v),n in sorted(D.items())[:10]: print("   显示 0x%08X <- 0x%08X x%d"%(a,v,n))
for (a,v),n in sorted(LAY.items())[:10]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
for pg,n in sorted(FB.items())[:10]: print("   帧缓冲页 0x%05X000 x%d"%(pg,n))
print("槽68 状态=%s"%u8(TB+0x3B))
