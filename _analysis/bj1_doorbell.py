
"""实验：把 0x20800500 当成「自清零门铃」——写入后立即读回 0。
看固件的重试是否减少、是否推进到层数据上传。"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()

def run(selfclear):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    TCB66=0x409F8008+66*0xF0; DISP=0x40BBDA60
    STUB=0x0F000FF0; STK=0x0F0007F0
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(DISP+0x44, b"\x01")
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
    uc.reg_write(UC_ARM_REG_R0, TCB66); uc.reg_write(UC_ARM_REG_R1, 0)
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c.max_ins=c.ins+300_000; c._stop_reason=""
    c.run(entry=0x0213F068, max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    uc.mem_write(0xD0002054, (2).to_bytes(4,"little"))
    T={0x024F4D40:"upload entry",0x024F4D50:"A store",0x024F4D98:"0x20814000 store",
       0x024F409C:"doorbell set",0x02703BF0:"poll isSet",0x02714F54:"start-work"}
    hh={x:0 for x in T}
    def p1(uc,address,size,user):
        if address in hh: hh[address]+=1
    hp=uc.hook_add(unicorn.UC_HOOK_CODE,p1)
    if selfclear:
        def onw(uc,access,address,size,value,user):
            if 0x20800500<=address<0x20800504:
                uc.mem_write(0x20800500, b"\x00\x00\x00\x00")
        uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    c.timer_enable=True; c._stop_reason=""
    st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
    return o["ok"], st, hh, T

for sc in (False, True):
    ok,st,hh,T=run(sc)
    tag="自清零开" if sc else "自清零关"
    print("=== %s : 唤醒=%s stop=%s ticks=%d ==="%(tag,ok,st["stop_reason"],st["timer_ticks"]))
    for a in sorted(T,key=lambda x:T[x]):
        print("   %-20s 0x%08X  %d"%(T[a],a,hh[a]))
    print("")
