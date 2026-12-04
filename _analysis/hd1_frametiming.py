
"""给取帧函数读的那 14 个寄存器造不同的「时序」，看能否让它拿到一帧。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
LO=0x20001C00; HI=0x20001D40

def trial(mode, n=15_000_000):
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
    CNT=[0]
    def onr(uc,access,address,size,value,user):
        if 0x20000000<=address<0x30000000:
            if LO<=address<HI:
                CNT[0]+=1
                if mode=="all1": v=0xFFFFFFFF
                elif mode=="one":  v=1
                elif mode=="cnt": v=CNT[0]&0xFFFFFFFF
                elif mode=="tog": v=(CNT[0]&1)
                elif mode=="zero": v=0
                elif mode=="hi31": v=0x7FFFFFFF
                else: v=0
            else:
                SAT.add(address); v=0xFFFFFFFF
            try: uc.mem_write(address, v.to_bytes(4,"little")[:max(size,4)] if size<=4 else b"\xff"*size)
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
    h=u32(0x40A02B28)
    if h and h!=0x40A02B28: call(0x0213F0C8,[h,0x00],300_000)
    c.timer_enable=True; c._stop_reason=""
    try: c.run(entry=pc0,max_ins=c.ins+n)
    except Exception: pass
    return u8(TB+0x3B), len(SAT), sum(D.values()), sum(LAY.values()), sum(FB.values()), CNT[0]

for m in ("all1","one","cnt","tog","zero","hi31"):
    st,sat,d,lay,fb,cnt=trial(m)
    print("%-5s -> 状态=%s 供位=%3d 显示=%d 层表=%d 帧缓冲=%d (1C/1D 读 %d 次)"%(m,st,sat,d,lay,fb,cnt))
